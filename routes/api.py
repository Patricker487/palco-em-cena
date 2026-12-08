
from functools import wraps

from flask import Blueprint, jsonify, request, current_app, g
from flask_wtf.csrf import CSRFProtect
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from sqlalchemy import or_, func
from datetime import date, datetime, timezone

from extensions import csrf, db
from models.usuario import Usuario
from models.turma import Turma
from models.avaliacao import (
    Apresentacao,
    Avaliacao,
    NotaAvaliacao,
    CRITERIOS_AVALIACAO
)


api_bp = Blueprint("api", __name__, url_prefix="/api/v1")

TEMPO_TOKEN = 60 * 60 * 24 * 7


# ==================================================
# AUTENTICAÇÃO
# ==================================================

def criar_serializer():
    return URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"],
        salt="palco-em-cena-api-v2"
    )


def exigir_token(funcao):
    @wraps(funcao)
    def decorada(*args, **kwargs):

        autorizacao = request.headers.get("Authorization", "")

        if not autorizacao.startswith("Bearer "):
            return jsonify({
                "erro": "Token não informado."
            }), 401

        token = autorizacao.replace("Bearer ", "", 1).strip()

        try:
            dados = criar_serializer().loads(
                token,
                max_age=TEMPO_TOKEN
            )

        except SignatureExpired:
            return jsonify({
                "erro": "Token expirado."
            }), 401

        except BadSignature:
            return jsonify({
                "erro": "Token inválido."
            }), 401

        usuario = Usuario.query.filter_by(
            id=dados.get("usuario_id"),
            ativo=True
        ).first()

        if not usuario:
            return jsonify({
                "erro": "Usuário inexistente ou desativado."
            }), 401

        g.usuario_api = usuario

        return funcao(*args, **kwargs)

    return decorada


def perfis_required(*perfis):
    def decorador(funcao):
        @wraps(funcao)
        def decorada(*args, **kwargs):

            if g.usuario_api.perfil not in perfis:
                return jsonify({
                    "erro": "Você não possui permissão para acessar este recurso."
                }), 403

            return funcao(*args, **kwargs)

        return decorada

    return decorador


# ==================================================
# STATUS
# ==================================================

@api_bp.route("/status", methods=["GET"])
def status():
    return jsonify({
        "status": "online",
        "aplicacao": "Palco em Cena",
        "versao_api": "1.0"
    }), 200
# ==================================================
# LOGIN
# ==================================================

@api_bp.route("/auth/login", methods=["POST"])
@csrf.exempt
def login_api():

    dados = request.get_json(silent=True) or {}

    email = dados.get("email", "").strip().lower()
    senha = dados.get("password", "")

    if not email or not senha:
        return jsonify({
            "erro": "Informe e-mail e senha."
        }), 400

    usuario = Usuario.query.filter_by(
        email=email,
        ativo=True
    ).first()

    if not usuario or not usuario.check_password(senha):
        return jsonify({
            "erro": "E-mail ou senha incorretos."
        }), 401

    token = criar_serializer().dumps({
        "usuario_id": usuario.id
    })

    return jsonify({
        "mensagem": "Autenticação realizada com sucesso.",
        "token": token,
        "tipo": "Bearer",
        "expira_em": TEMPO_TOKEN,
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome,
            "email": usuario.email,
            "perfil": usuario.perfil
        }
    }), 200


# ==================================================
# USUÁRIO AUTENTICADO
# ==================================================

@api_bp.route("/auth/me", methods=["GET"])
@exigir_token
def usuario_autenticado():

    usuario = g.usuario_api

    return jsonify({
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome,
            "email": usuario.email,
            "perfil": usuario.perfil
        }
    }), 200


# ==================================================
# ADMINISTRAÇÃO DE USUÁRIOS
# ==================================================

def serializar_usuario(usuario):
    return {
        "id": usuario.id,
        "nome": usuario.nome,
        "email": usuario.email,
        "perfil": usuario.perfil,
        "ativo": usuario.ativo,
        "turma_id": usuario.turma_id if usuario.perfil == "aluno" else None,
        "turma": usuario.turma.nome if usuario.perfil == "aluno" and usuario.turma else None
    }


@api_bp.route("/usuarios", methods=["GET"])
@exigir_token
@perfis_required("admin")
def listar_usuarios():
    termo = request.args.get("q", "").strip()
    consulta = Usuario.query

    if termo:
        busca = f"%{termo}%"
        consulta = consulta.filter(
            or_(Usuario.nome.ilike(busca), Usuario.email.ilike(busca))
        )

    usuarios = consulta.order_by(Usuario.nome.asc()).all()
    return jsonify({
        "usuarios": [serializar_usuario(usuario) for usuario in usuarios]
    }), 200


def validar_dados_usuario(dados, usuario=None):
    nome = str(dados.get("nome", "")).strip()
    email = str(dados.get("email", "")).strip().lower()
    perfil = str(dados.get("perfil", "")).strip()

    if not nome or not email:
        return None, "Informe nome e e-mail.", 400

    if usuario and usuario.perfil == "admin":
        if perfil != "admin":
            return None, "Não é possível alterar o perfil de uma conta administrativa.", 400
    elif perfil not in ("professor", "aluno"):
        return None, "Perfil inválido.", 400

    existente = Usuario.query.filter_by(email=email).first()
    if existente and (usuario is None or existente.id != usuario.id):
        return None, "Já existe uma conta com esse e-mail.", 409

    turma = None
    if perfil == "aluno":
        turma_id = dados.get("turma_id")
        try:
            turma_id = int(turma_id) if turma_id not in (None, "") else None
        except (TypeError, ValueError):
            return None, "Turma inválida.", 400

        turma = db.session.get(Turma, turma_id) if turma_id else None
        if turma is None:
            return None, "Selecione uma turma para o aluno.", 400

    senha = dados.get("senha")
    if usuario is None and (not isinstance(senha, str) or len(senha) < 8):
        return None, "A senha deve ter pelo menos 8 caracteres.", 400
    if usuario is not None and senha not in (None, ""):
        if not isinstance(senha, str) or len(senha) < 8:
            return None, "A nova senha precisa ter pelo menos 8 caracteres.", 400

    return {
        "nome": nome,
        "email": email,
        "perfil": perfil,
        "senha": senha,
        "turma": turma
    }, None, None


@api_bp.route("/usuarios", methods=["POST"])
@exigir_token
@perfis_required("admin")
@csrf.exempt
def criar_usuario():
    dados = request.get_json(silent=True) or {}
    dados_validados, erro, status = validar_dados_usuario(dados)
    if erro:
        return jsonify({"erro": erro}), status

    usuario = Usuario(
        nome=dados_validados["nome"],
        email=dados_validados["email"],
        perfil=dados_validados["perfil"],
        ativo=True,
        turma=dados_validados["turma"] if dados_validados["perfil"] == "aluno" else None
    )
    usuario.set_password(dados_validados["senha"])
    db.session.add(usuario)
    db.session.commit()

    return jsonify({
        "mensagem": "Usuário cadastrado com sucesso.",
        "usuario": serializar_usuario(usuario)
    }), 201


@api_bp.route("/usuarios/<int:usuario_id>", methods=["PUT", "PATCH"])
@exigir_token
@perfis_required("admin")
@csrf.exempt
def editar_usuario(usuario_id):
    usuario = db.session.get(Usuario, usuario_id)
    if not usuario:
        return jsonify({"erro": "Usuário não encontrado."}), 404

    dados = request.get_json(silent=True) or {}
    if request.method == "PATCH":
        dados = {
            "nome": dados.get("nome", usuario.nome),
            "email": dados.get("email", usuario.email),
            "perfil": dados.get("perfil", usuario.perfil),
            "turma_id": dados.get("turma_id", usuario.turma_id),
            "senha": dados.get("senha")
        }

    dados_validados, erro, status = validar_dados_usuario(dados, usuario)
    if erro:
        return jsonify({"erro": erro}), status

    if usuario.id == g.usuario_api.id and dados_validados["perfil"] != "admin":
        return jsonify({
            "erro": "Você não pode remover seu próprio perfil de administrador."
        }), 400

    usuario.nome = dados_validados["nome"]
    usuario.email = dados_validados["email"]
    usuario.perfil = dados_validados["perfil"]
    usuario.turma = dados_validados["turma"] if usuario.perfil == "aluno" else None

    if dados_validados["senha"]:
        usuario.set_password(dados_validados["senha"])

    db.session.commit()
    return jsonify({
        "mensagem": "Usuário atualizado com sucesso.",
        "usuario": serializar_usuario(usuario)
    }), 200


@api_bp.route("/usuarios/<int:usuario_id>/alternar-status", methods=["POST"])
@exigir_token
@perfis_required("admin")
@csrf.exempt
def alternar_status_usuario(usuario_id):
    usuario = db.session.get(Usuario, usuario_id)
    if not usuario:
        return jsonify({"erro": "Usuário não encontrado."}), 404

    if usuario.id == g.usuario_api.id:
        return jsonify({
            "erro": "Você não pode desativar sua própria conta."
        }), 400

    if usuario.ativo and usuario.perfil == "admin":
        total = Usuario.query.filter_by(perfil="admin", ativo=True).count()
        if total <= 1:
            return jsonify({
                "erro": "Não é possível desativar o único administrador ativo."
            }), 400

    usuario.ativo = not usuario.ativo
    db.session.commit()
    return jsonify({
        "mensagem": "Status da conta atualizado.",
        "usuario": serializar_usuario(usuario)
    }), 200


# ==================================================
# TURMAS
# ==================================================

@api_bp.route("/turmas", methods=["GET"])
@exigir_token
@perfis_required("admin", "professor")
def listar_turmas():

    resultados = (
        db.session.query(
            Turma,
            func.count(Usuario.id).label("total_alunos")
        )
        .outerjoin(
            Usuario,
            (Usuario.turma_id == Turma.id)
            & (Usuario.perfil == "aluno")
            & (Usuario.ativo.is_(True))
        )
        .group_by(Turma.id)
        .order_by(Turma.id)
        .all()
    )

    return jsonify({
        "turmas": [
            {
                "id": turma.id,
                "nome": turma.nome,
                "total_alunos": total_alunos
            }
            for turma, total_alunos in resultados
        ]
    }), 200


@api_bp.route("/turmas/<int:turma_id>", methods=["GET"])
@exigir_token
@perfis_required("admin", "professor")
def detalhes_turma(turma_id):

    turma = db.session.get(Turma, turma_id)

    if not turma:
        return jsonify({
            "erro": "Turma não encontrada."
        }), 404

    alunos = (
        Usuario.query
        .filter_by(
            turma_id=turma.id,
            perfil="aluno",
            ativo=True
        )
        .order_by(Usuario.nome.asc())
        .all()
    )

    return jsonify({
        "turma": {
            "id": turma.id,
            "nome": turma.nome,
            "alunos": [
                {
                    "id": aluno.id,
                    "nome": aluno.nome,
                    "email": aluno.email
                }
                for aluno in alunos
            ]
        }
    }), 200


# ==================================================
# APRESENTAÇÕES
# ==================================================

@api_bp.route("/apresentacoes", methods=["GET"])
@exigir_token
def listar_apresentacoes():

    usuario = g.usuario_api

    if usuario.perfil in ("admin", "professor"):

        consulta = Apresentacao.query

    elif usuario.perfil == "aluno":

        consulta = (
            Apresentacao.query
            .join(Apresentacao.participantes)
            .filter(Usuario.id == usuario.id)
        )

    else:
        return jsonify({
            "erro": "Perfil sem permissão."
        }), 403

    apresentacoes = (
        consulta
        .order_by(Apresentacao.data.desc())
        .all()
    )

    resultado = []

    for apresentacao in apresentacoes:

        participantes = apresentacao.participantes

        # O aluno recebe somente os próprios dados
        if usuario.perfil == "aluno":
            participantes = [
                aluno for aluno in participantes
                if aluno.id == usuario.id
            ]

        resultado.append({
            "id": apresentacao.id,
            "titulo": apresentacao.titulo,
            "data": apresentacao.data.isoformat(),
            "descricao": apresentacao.descricao,
            "criada_por_id": apresentacao.criada_por_id,
            "participantes": [
                {
                    "id": aluno.id,
                    "nome": aluno.nome
                }
                for aluno in participantes
            ]
        })

    return jsonify({
        "apresentacoes": resultado
    }), 200


@api_bp.route("/apresentacoes", methods=["POST"])
@exigir_token
@perfis_required("admin", "professor")
@csrf.exempt
def criar_apresentacao():
    dados = request.get_json(silent=True) or {}
    titulo = str(dados.get("titulo", "")).strip()
    descricao = str(dados.get("descricao", "")).strip()
    data_texto = str(dados.get("data", "")).strip()
    participantes_ids = dados.get("participantes", [])

    if not titulo or not data_texto:
        return jsonify({
            "erro": "Informe o título e a data da apresentação."
        }), 400

    try:
        data_apresentacao = date.fromisoformat(data_texto)
    except ValueError:
        return jsonify({"erro": "Informe uma data válida."}), 400

    if not isinstance(participantes_ids, list) or not participantes_ids:
        return jsonify({
            "erro": "Selecione pelo menos um participante."
        }), 400

    try:
        ids = {int(valor) for valor in participantes_ids}
    except (TypeError, ValueError):
        return jsonify({
            "erro": "Seleção de participantes inválida."
        }), 400

    participantes = (
        Usuario.query
        .filter(
            Usuario.id.in_(ids),
            Usuario.perfil == "aluno",
            Usuario.ativo.is_(True)
        )
        .all()
    )

    if len(participantes) != len(ids):
        return jsonify({
            "erro": "Um ou mais participantes são inválidos."
        }), 400

    apresentacao = Apresentacao(
        titulo=titulo,
        data=data_apresentacao,
        descricao=descricao,
        criada_por_id=g.usuario_api.id,
        participantes=participantes
    )
    db.session.add(apresentacao)
    db.session.commit()

    return jsonify({
        "mensagem": "Apresentação cadastrada com sucesso.",
        "apresentacao": {
            "id": apresentacao.id,
            "titulo": apresentacao.titulo,
            "data": apresentacao.data.isoformat(),
            "descricao": apresentacao.descricao,
            "criada_por_id": apresentacao.criada_por_id,
            "participantes": [
                {"id": participante.id, "nome": participante.nome}
                for participante in apresentacao.participantes
            ]
        }
    }), 201


# ==================================================
# AVALIAÇÕES
# ==================================================

@api_bp.route("/apresentacoes/<int:apresentacao_id>/avaliacoes", methods=["POST"])
@exigir_token
@perfis_required("admin", "professor")
@csrf.exempt
def criar_avaliacao(apresentacao_id):
    apresentacao = db.session.get(Apresentacao, apresentacao_id)
    if not apresentacao:
        return jsonify({"erro": "Apresentação não encontrada."}), 404

    dados = request.get_json(silent=True) or {}
    tipo = str(dados.get("tipo", "")).strip()
    observacoes = str(dados.get("observacoes", "")).strip()
    aluno_id = dados.get("aluno_id")

    if tipo not in ("individual", "coletiva"):
        return jsonify({
            "erro": "Selecione um tipo de avaliação válido."
        }), 400

    aluno = None
    if tipo == "individual":
        try:
            aluno_id = int(aluno_id)
        except (TypeError, ValueError):
            return jsonify({
                "erro": "Selecione um participante válido."
            }), 400

        aluno = next(
            (
                participante
                for participante in apresentacao.participantes
                if participante.id == aluno_id
                and participante.ativo
            ),
            None
        )
        if aluno is None:
            return jsonify({
                "erro": "Selecione um participante válido."
            }), 400

    notas = dados.get("notas")
    if not isinstance(notas, dict):
        return jsonify({
            "erro": "Informe as notas dos cinco critérios."
        }), 400

    notas_validadas = []
    for criterio in CRITERIOS_AVALIACAO:
        pontuacao = notas.get(criterio)
        if not isinstance(pontuacao, int) or isinstance(pontuacao, bool):
            return jsonify({
                "erro": "Todas as notas devem estar entre 1 e 10."
            }), 400
        if not 1 <= pontuacao <= 10:
            return jsonify({
                "erro": "Todas as notas devem estar entre 1 e 10."
            }), 400
        notas_validadas.append((criterio, pontuacao))

    avaliacao = Avaliacao(
        apresentacao_id=apresentacao.id,
        professor_id=g.usuario_api.id,
        aluno_id=aluno.id if aluno else None,
        tipo=tipo,
        observacoes=observacoes,
        publicada=False
    )
    db.session.add(avaliacao)

    for criterio, pontuacao in notas_validadas:
        db.session.add(NotaAvaliacao(
            avaliacao=avaliacao,
            criterio=criterio,
            pontuacao=pontuacao
        ))

    db.session.commit()
    return jsonify({
        "mensagem": "Avaliação salva como rascunho.",
        "avaliacao": {
            "id": avaliacao.id,
            "apresentacao_id": avaliacao.apresentacao_id,
            "tipo": avaliacao.tipo,
            "aluno_id": avaliacao.aluno_id,
            "observacoes": avaliacao.observacoes,
            "publicada": avaliacao.publicada
        }
    }), 201


@api_bp.route("/avaliacoes/<int:avaliacao_id>/publicar", methods=["POST"])
@exigir_token
@perfis_required("admin", "professor")
@csrf.exempt
def publicar_avaliacao(avaliacao_id):
    avaliacao = db.session.get(Avaliacao, avaliacao_id)
    if not avaliacao:
        return jsonify({"erro": "Avaliação não encontrada."}), 404

    avaliacao.publicada = True
    db.session.commit()
    return jsonify({
        "mensagem": "Avaliação publicada com sucesso.",
        "avaliacao": {
            "id": avaliacao.id,
            "publicada": avaliacao.publicada
        }
    }), 200


@api_bp.route("/avaliacoes", methods=["GET"])
@exigir_token
def listar_avaliacoes():

    usuario = g.usuario_api

    if usuario.perfil in ("admin", "professor"):

        consulta = Avaliacao.query

    elif usuario.perfil == "aluno":

        consulta = (
            Avaliacao.query
            .join(Avaliacao.apresentacao)
            .join(Apresentacao.participantes)
            .filter(
                Usuario.id == usuario.id,
                Avaliacao.publicada.is_(True)
            )
            .filter(
                or_(
                    Avaliacao.tipo == "coletiva",
                    Avaliacao.aluno_id == usuario.id
                )
            )
        )

    else:
        return jsonify({
            "erro": "Perfil sem permissão."
        }), 403

    avaliacoes = (
        consulta
        .order_by(Avaliacao.criada_em.desc())
        .all()
    )

    resultado = []

    for avaliacao in avaliacoes:

        resultado.append({
            "id": avaliacao.id,
            "apresentacao_id": avaliacao.apresentacao_id,
            "apresentacao": avaliacao.apresentacao.titulo,
            "professor_id": avaliacao.professor_id,
            "aluno_id": avaliacao.aluno_id,
            "tipo": avaliacao.tipo,
            "observacoes": avaliacao.observacoes,
            "publicada": avaliacao.publicada,
            "criada_em": avaliacao.criada_em.isoformat(),
            "notas": [
                {
                    "criterio": nota.criterio,
                    "nome_criterio": CRITERIOS_AVALIACAO.get(
                        nota.criterio,
                        nota.criterio
                    ),
                    "pontuacao": nota.pontuacao
                }
                for nota in avaliacao.notas
            ]
        })

    return jsonify({
        "avaliacoes": resultado
    }), 200


# ==================================================
# SINCRONIZAÇÃO DOS DADOS
# ==================================================

@api_bp.route("/sync", methods=["GET"])
@exigir_token
def sincronizar_dados():

    usuario = g.usuario_api

    # Verifica os perfis autorizados
    if usuario.perfil not in ("admin", "professor", "aluno"):
        return jsonify({
            "erro": "Perfil sem permissão para sincronização."
        }), 403

    # --------------------------------------------------
    # TURMAS
    # --------------------------------------------------

    turmas = []

    if usuario.perfil in ("admin", "professor"):

        resultados_turmas = (
            db.session.query(
                Turma,
                func.count(Usuario.id).label("total_alunos")
            )
            .outerjoin(
                Usuario,
                (Usuario.turma_id == Turma.id)
                & (Usuario.perfil == "aluno")
                & (Usuario.ativo.is_(True))
            )
            .group_by(Turma.id)
            .order_by(Turma.id)
            .all()
        )

        turmas = []

        for turma, total_alunos in resultados_turmas:
            alunos = (
                Usuario.query
                .filter_by(
                    turma_id=turma.id,
                    perfil="aluno",
                    ativo=True
                )
                .order_by(Usuario.nome.asc())
                .all()
            )

            turmas.append({
                "id": turma.id,
                "nome": turma.nome,
                "total_alunos": total_alunos,
                "alunos": [
                    {
                        "id": aluno.id,
                        "nome": aluno.nome,
                        "email": aluno.email
                    }
                    for aluno in alunos
                ]
            })

    # --------------------------------------------------
    # APRESENTAÇÕES
    # --------------------------------------------------

    if usuario.perfil in ("admin", "professor"):

        consulta_apresentacoes = Apresentacao.query

    else:

        consulta_apresentacoes = (
            Apresentacao.query
            .join(Apresentacao.participantes)
            .filter(Usuario.id == usuario.id)
            .distinct()
        )

    apresentacoes = (
        consulta_apresentacoes
        .order_by(Apresentacao.data.desc())
        .all()
    )

    resultado_apresentacoes = []

    for apresentacao in apresentacoes:

        participantes = apresentacao.participantes

        # O aluno só recebe os próprios dados
        if usuario.perfil == "aluno":
            participantes = [
                aluno for aluno in participantes
                if aluno.id == usuario.id
            ]

        resultado_apresentacoes.append({
            "id": apresentacao.id,
            "titulo": apresentacao.titulo,
            "data": apresentacao.data.isoformat(),
            "descricao": apresentacao.descricao,
            "criada_por_id": apresentacao.criada_por_id,
            "participantes": [
                {
                    "id": aluno.id,
                    "nome": aluno.nome
                }
                for aluno in participantes
            ]
        })

    # --------------------------------------------------
    # AVALIAÇÕES
    # --------------------------------------------------

    if usuario.perfil in ("admin", "professor"):

        consulta_avaliacoes = Avaliacao.query

    else:

        consulta_avaliacoes = (
            Avaliacao.query
            .join(Avaliacao.apresentacao)
            .join(Apresentacao.participantes)
            .filter(
                Usuario.id == usuario.id,
                Avaliacao.publicada.is_(True)
            )
            .filter(
                or_(
                    Avaliacao.tipo == "coletiva",
                    Avaliacao.aluno_id == usuario.id
                )
            )
            .distinct()
        )

    avaliacoes = (
        consulta_avaliacoes
        .order_by(Avaliacao.criada_em.desc())
        .all()
    )

    resultado_avaliacoes = []

    for avaliacao in avaliacoes:

        resultado_avaliacoes.append({
            "id": avaliacao.id,
            "apresentacao_id": avaliacao.apresentacao_id,
            "apresentacao": avaliacao.apresentacao.titulo,
            "professor_id": avaliacao.professor_id,
            "aluno_id": avaliacao.aluno_id,
            "tipo": avaliacao.tipo,
            "observacoes": avaliacao.observacoes,
            "publicada": avaliacao.publicada,
            "criada_em": avaliacao.criada_em.isoformat(),
            "notas": [
                {
                    "criterio": nota.criterio,
                    "nome_criterio": CRITERIOS_AVALIACAO.get(
                        nota.criterio,
                        nota.criterio
                    ),
                    "pontuacao": nota.pontuacao
                }
                for nota in avaliacao.notas
            ]
        })

    # --------------------------------------------------
    # USUÁRIOS (somente administração)
    # --------------------------------------------------

    usuarios = []
    if usuario.perfil == "admin":
        usuarios = [
            serializar_usuario(conta)
            for conta in Usuario.query.order_by(Usuario.nome.asc()).all()
        ]

    # --------------------------------------------------
    # RESPOSTA DA SINCRONIZAÇÃO
    # --------------------------------------------------

    return jsonify({
        "versao_estrutura": 1,
        "sincronizado_em": datetime.now(
            timezone.utc
        ).isoformat(),

        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome,
            "email": usuario.email,
            "perfil": usuario.perfil
        },

        "dados": {
            "turmas": turmas,
            "apresentacoes": resultado_apresentacoes,
            "avaliacoes": resultado_avaliacoes,
            "usuarios": usuarios
        }

    }), 200