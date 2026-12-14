import ipaddress
import re
import socket

from zeroconf import Error as ZeroconfError
from zeroconf import ServiceInfo, Zeroconf


SERVICE_TYPE = "_palcoemcena._tcp.local."


def obter_enderecos_ipv4():
    enderecos = []

    try:
        resultados = socket.getaddrinfo(
            socket.gethostname(),
            None,
            socket.AF_INET,
            socket.SOCK_STREAM
        )
    except socket.gaierror as erro:
        raise OSError(
            "Não foi possível localizar os endereços IPv4 deste computador."
        ) from erro

    for resultado in resultados:
        endereco = ipaddress.IPv4Address(resultado[4][0])
        if not endereco.is_loopback and not endereco.is_link_local:
            texto = str(endereco)
            if texto not in enderecos:
                enderecos.append(texto)

    if not enderecos:
        raise OSError(
            "Nenhum endereço IPv4 de rede local foi encontrado para anunciar o servidor."
        )

    return enderecos


def criar_info_servico(porta, hostname, enderecos):
    identificador = re.sub(
        r"[^A-Za-z0-9-]",
        "-",
        hostname
    ).strip("-") or "servidor"
    identificador = identificador[:45]
    nome_local = f"palco-em-cena-{identificador.lower()}.local."
    nome_servico = f"Palco em Cena ({identificador}).{SERVICE_TYPE}"
    enderecos_binarios = [
        ipaddress.IPv4Address(endereco).packed
        for endereco in enderecos
    ]

    return ServiceInfo(
        SERVICE_TYPE,
        nome_servico,
        addresses=enderecos_binarios,
        port=porta,
        properties={
            b"app": b"palco-em-cena",
            b"api": b"/api/v1"
        },
        server=nome_local
    )


class AnuncioServidor:
    def __init__(self, zeroconf, info):
        self._zeroconf = zeroconf
        self._info = info
        self._encerrado = False

    def fechar(self):
        if self._encerrado:
            return

        self._encerrado = True
        try:
            self._zeroconf.unregister_service(self._info)
        finally:
            self._zeroconf.close()


def anunciar_servidor(porta):
    info = criar_info_servico(
        porta,
        socket.gethostname(),
        obter_enderecos_ipv4()
    )
    zeroconf = Zeroconf()
    try:
        zeroconf.register_service(info, allow_name_change=True)
    except (OSError, ValueError, ZeroconfError):
        zeroconf.close()
        raise

    return AnuncioServidor(zeroconf, info)
