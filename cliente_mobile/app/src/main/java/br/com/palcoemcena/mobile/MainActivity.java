package br.com.palcoemcena.mobile;

import android.app.Activity;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final int PURPLE = Color.rgb(109, 76, 154);
    private static final int DARK_PURPLE = Color.rgb(69, 43, 104);
    private static final int TEXT = Color.rgb(40, 35, 46);
    private static final int MUTED = Color.rgb(105, 98, 112);
    private static final int BACKGROUND = Color.rgb(247, 245, 249);

    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    private SecureStore store;
    private LinearLayout root;
    private EditText apiUrlField;
    private EditText emailField;
    private EditText passwordField;
    private TextView messageView;
    private TextView appMessageView;
    private JSONObject currentCache;
    private String currentBaseUrl;
    private String currentToken;
    private boolean offline;
    private String selectedSection = "inicio";

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        try {
            store = new SecureStore(this);
            showLogin("");
        } catch (RuntimeException error) {
            showFatal("Não foi possível iniciar o armazenamento seguro do aplicativo.");
        }
    }

    @Override
    protected void onDestroy() {
        executor.shutdownNow();
        super.onDestroy();
    }

    private void showLogin(String message) {
        root = createRoot();
        ScrollView scroll = new ScrollView(this);
        LinearLayout form = new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        form.setPadding(dp(24), dp(36), dp(24), dp(32));
        scroll.addView(form);
        root.addView(scroll, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        ));

        TextView title = text("Palco em Cena", 30, DARK_PURPLE, true);
        form.addView(title);
        TextView subtitle = text(
                "Acesse seus dados autorizados e sincronizados.",
                16,
                MUTED,
                false
        );
        addViewWithSpace(form, subtitle, 8);

        form.addView(label("Endereço da API"));
        apiUrlField = input("https://servidor:5000", InputType.TYPE_CLASS_TEXT
                | InputType.TYPE_TEXT_VARIATION_URI);
        apiUrlField.setText(store.getApiUrl());
        form.addView(apiUrlField);
        addViewWithSpace(form, text(
                "No celular, informe o endereço acessível do servidor (por exemplo, o IP da rede local).",
                13,
                MUTED,
                false
        ), 6);
        addViewWithSpace(form, text(
                "Use HTTP somente em uma rede confiável. Em redes públicas, configure HTTPS.",
                13,
                MUTED,
                false
        ), 4);

        form.addView(label("E-mail"));
        emailField = input("seu@email.com", InputType.TYPE_CLASS_TEXT
                | InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS);
        form.addView(emailField);

        form.addView(label("Senha"));
        passwordField = input("Senha", InputType.TYPE_CLASS_TEXT
                | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        form.addView(passwordField);

        messageView = text(message, 14, Color.rgb(174, 45, 54), false);
        addViewWithSpace(form, messageView, 12);

        Button loginButton = button("Entrar e sincronizar");
        addViewWithSpace(form, loginButton, 8);
        loginButton.setOnClickListener(view -> loginOnline(loginButton));

        Button offlineButton = button("Acessar cache offline");
        offlineButton.setBackgroundTintList(ColorStateList.valueOf(DARK_PURPLE));
        offlineButton.setVisibility(store.hasCache() ? View.VISIBLE : View.GONE);
        addViewWithSpace(form, offlineButton, 8);
        offlineButton.setOnClickListener(view -> loginOffline(offlineButton));

        setContentView(root);
    }

    private void loginOnline(Button button) {
        final String email = emailField.getText().toString().trim();
        final String password = passwordField.getText().toString();
        final String baseUrl;
        if (email.isEmpty() || password.isEmpty()) {
            setMessage("Informe e-mail e senha.");
            return;
        }
        try {
            baseUrl = ApiClient.normalizeBaseUrl(apiUrlField.getText().toString());
            store.setApiUrl(baseUrl);
        } catch (IllegalArgumentException | IOException error) {
            setMessage(error.getMessage());
            return;
        }

        setBusy(button, true);
        setMessage("Conectando e sincronizando dados...");
        executor.execute(() -> {
            try {
                ApiClient api = new ApiClient();
                JSONObject login = api.login(baseUrl, email, password);
                String token = login.getString("token");
                JSONObject sync = api.synchronize(baseUrl, token);
                JSONObject user = sync.getJSONObject("usuario");
                JSONObject data = sync.getJSONObject("dados");
                String syncedAt = sync.getString("sincronizado_em");
                store.saveCache(email, password, user, data, syncedAt);
                JSONObject cache = store.loadCacheForEmail(email);
                mainHandler.post(() -> {
                    passwordField.setText("");
                    currentBaseUrl = baseUrl;
                    currentToken = token;
                    offline = false;
                    currentCache = cache;
                    showApp("");
                });
            } catch (IOException | JSONException | RuntimeException error) {
                String message = readableError(error);
                mainHandler.post(() -> {
                    setBusy(button, false);
                    setMessage(message);
                });
            }
        });
    }

    private void loginOffline(Button button) {
        String email = emailField.getText().toString().trim();
        String password = passwordField.getText().toString();
        if (email.isEmpty() || password.isEmpty()) {
            setMessage("Informe o e-mail e a senha usados na última sincronização.");
            return;
        }

        setBusy(button, true);
        setMessage("Verificando acesso ao cache local...");
        executor.execute(() -> {
            try {
                JSONObject cache = store.loadCacheForEmail(email);
                if (cache == null || !store.verifyPassword(cache, password)) {
                    throw new IOException("Conta ou senha não correspondem ao cache local.");
                }
                mainHandler.post(() -> {
                    passwordField.setText("");
                    currentBaseUrl = store.getApiUrl();
                    currentToken = null;
                    offline = true;
                    currentCache = cache;
                    showApp("");
                });
            } catch (IOException | RuntimeException error) {
                mainHandler.post(() -> {
                    setBusy(button, false);
                    setMessage(readableError(error));
                });
            }
        });
    }

    private void synchronize() {
        if (currentToken == null || currentBaseUrl == null) {
            return;
        }
        setMessageForApp("Sincronizando...");
        executor.execute(() -> {
            try {
                JSONObject sync = new ApiClient().synchronize(currentBaseUrl, currentToken);
                JSONObject user = sync.getJSONObject("usuario");
                JSONObject data = sync.getJSONObject("dados");
                String email = user.optString("email");
                store.updateCache(
                        email,
                        user,
                        data,
                        sync.getString("sincronizado_em")
                );
                JSONObject cache = store.loadCacheForEmail(email);
                mainHandler.post(() -> {
                    currentCache = cache;
                    offline = false;
                    showApp("Dados sincronizados com sucesso.");
                });
            } catch (IOException | JSONException | RuntimeException error) {
                mainHandler.post(() -> {
                    try {
                        JSONObject cache = store.loadCacheForEmail(
                                currentCache.getJSONObject("usuario").optString("email")
                        );
                        if (cache != null) {
                            currentCache = cache;
                            currentToken = null;
                            offline = true;
                            showApp("Não foi possível atualizar. Exibindo o último cache.");
                        } else {
                            setMessageForApp(readableError(error));
                        }
                    } catch (IOException | JSONException | RuntimeException cacheError) {
                        setMessageForApp(readableError(cacheError));
                    }
                });
            }
        });
    }

    private void showApp(String message) {
        root = createRoot();
        appMessageView = null;
        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.setPadding(dp(18), dp(18), dp(18), dp(14));
        header.setOrientation(LinearLayout.HORIZONTAL);

        JSONObject user = currentCache.optJSONObject("usuario");
        String name = user == null ? "Usuário" : user.optString("nome", "Usuário");
        TextView userText = text(name + "\n" + profileName(user == null ? "" : user.optString("perfil")),
                16, DARK_PURPLE, true);
        header.addView(userText, new LinearLayout.LayoutParams(0,
                ViewGroup.LayoutParams.WRAP_CONTENT, 1));
        Button exit = button("Sair");
        exit.setTextSize(13);
        header.addView(exit);
        exit.setOnClickListener(view -> {
            currentCache = null;
            currentToken = null;
            currentBaseUrl = null;
            selectedSection = "inicio";
            showLogin("");
        });
        root.addView(header);

        if (message != null && !message.isEmpty()) {
            appMessageView = text(message, 14, offline ? DARK_PURPLE : MUTED, false);
            appMessageView.setPadding(dp(18), dp(4), dp(18), dp(8));
            root.addView(appMessageView);
        }

        HorizontalScrollView navScroll = new HorizontalScrollView(this);
        navScroll.setHorizontalScrollBarEnabled(false);
        LinearLayout nav = new LinearLayout(this);
        nav.setOrientation(LinearLayout.HORIZONTAL);
        nav.setPadding(dp(10), dp(4), dp(10), dp(10));
        String[] sections = {"inicio", "turmas", "apresentacoes", "avaliacoes"};
        String[] labels = {"Início", "Turmas", "Apresentações", "Avaliações"};
        for (int i = 0; i < sections.length; i++) {
            final String section = sections[i];
            Button item = button(labels[i]);
            item.setTextSize(13);
            item.setPadding(dp(12), dp(4), dp(12), dp(4));
            item.setBackgroundTintList(ColorStateList.valueOf(
                    selectedSection.equals(section) ? PURPLE : Color.rgb(230, 225, 236)
            ));
            item.setTextColor(selectedSection.equals(section) ? Color.WHITE : DARK_PURPLE);
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    dp(42)
            );
            params.setMargins(dp(4), 0, dp(4), 0);
            nav.addView(item, params);
            item.setOnClickListener(view -> {
                selectedSection = section;
                showApp("");
            });
        }
        if (user != null && "admin".equals(user.optString("perfil"))) {
            Button users = button("Usuários");
            users.setTextSize(13);
            users.setPadding(dp(12), dp(4), dp(12), dp(4));
            users.setBackgroundTintList(ColorStateList.valueOf(
                    selectedSection.equals("usuarios") ? PURPLE : Color.rgb(230, 225, 236)
            ));
            users.setTextColor(selectedSection.equals("usuarios") ? Color.WHITE : DARK_PURPLE);
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.WRAP_CONTENT,
                    dp(42)
            );
            params.setMargins(dp(4), 0, dp(4), 0);
            nav.addView(users, params);
            users.setOnClickListener(view -> {
                selectedSection = "usuarios";
                showApp("");
            });
        }
        navScroll.addView(nav);
        root.addView(navScroll);

        ScrollView contentScroll = new ScrollView(this);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(18), dp(8), dp(18), dp(24));
        contentScroll.addView(content);
        root.addView(contentScroll, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                0,
                1
        ));
        if (offline) {
            addCard(content, "Modo offline", new String[]{
                    "Os dados exibidos são somente para leitura.",
                    "Última sincronização: " + formatDate(currentCache.optString("sincronizado_em"))
            });
        }
        if ("inicio".equals(selectedSection)) {
            renderHome(content);
        } else {
            renderList(content, selectedSection);
        }

        if (!offline) {
            Button refresh = button("Sincronizar agora");
            addViewWithSpace(content, refresh, 16);
            refresh.setOnClickListener(view -> synchronize());
        }
        setContentView(root);
    }

    private void renderHome(LinearLayout content) {
        JSONObject data = currentCache.optJSONObject("dados");
        if (data == null) {
            addCard(content, "Dados indisponíveis", new String[]{"Não há dados sincronizados para exibir."});
            return;
        }
        addCard(content, "Resumo", new String[]{
                "Turmas: " + count(data.optJSONArray("turmas")),
                "Apresentações: " + count(data.optJSONArray("apresentacoes")),
                "Avaliações: " + count(data.optJSONArray("avaliacoes"))
        });
        addCard(content, "Última atualização", new String[]{
                formatDate(currentCache.optString("sincronizado_em"))
        });
        if (offline) {
            addCard(content, "Acesso protegido", new String[]{
                    "Para atualizar os dados, conecte-se ao servidor e entre novamente."
            });
        }
    }

    private void renderList(LinearLayout content, String section) {
        JSONObject data = currentCache.optJSONObject("dados");
        if (data == null) {
            addCard(content, "Dados indisponíveis", new String[]{"Não há dados sincronizados para exibir."});
            return;
        }

        String key;
        String heading;
        if ("turmas".equals(section)) {
            key = "turmas";
            heading = "Turmas";
        } else if ("apresentacoes".equals(section)) {
            key = "apresentacoes";
            heading = "Apresentações";
        } else if ("avaliacoes".equals(section)) {
            key = "avaliacoes";
            heading = "Avaliações";
        } else {
            key = "usuarios";
            heading = "Usuários";
        }

        TextView title = text(heading, 24, DARK_PURPLE, true);
        addViewWithSpace(content, title, 4);
        JSONArray items = data.optJSONArray(key);
        if (items == null || items.length() == 0) {
            addCard(content, "Nada por aqui", new String[]{"Nenhum registro disponível."});
            return;
        }
        for (int index = 0; index < items.length(); index++) {
            JSONObject item = items.optJSONObject(index);
            if (item != null) {
                addCard(content, itemTitle(section, item), itemDetails(section, item));
            }
        }
    }

    private String itemTitle(String section, JSONObject item) {
        if ("turmas".equals(section)) return item.optString("nome", "Turma");
        if ("apresentacoes".equals(section)) return item.optString("titulo", "Apresentação");
        if ("avaliacoes".equals(section)) return item.optString("apresentacao", "Avaliação");
        return item.optString("nome", "Usuário");
    }

    private String[] itemDetails(String section, JSONObject item) {
        if ("turmas".equals(section)) {
            JSONArray students = item.optJSONArray("alunos");
            return new String[]{
                    "Alunos ativos: " + item.optInt("total_alunos", students == null ? 0 : students.length()),
                    "Participantes: " + names(students)
            };
        }
        if ("apresentacoes".equals(section)) {
            return new String[]{
                    "Data: " + formatDate(item.optString("data")),
                    "Descrição: " + nonEmpty(item.optString("descricao"), "Sem descrição."),
                    "Participantes: " + names(item.optJSONArray("participantes"))
            };
        }
        if ("avaliacoes".equals(section)) {
            JSONArray notes = item.optJSONArray("notas");
            StringBuilder details = new StringBuilder();
            details.append("Tipo: ").append(item.optString("tipo", "—"));
            details.append("\nStatus: ").append(item.optBoolean("publicada") ? "Publicada" : "Rascunho");
            details.append("\nObservações: ").append(nonEmpty(item.optString("observacoes"), "Nenhuma."));
            if (notes != null) {
                for (int i = 0; i < notes.length(); i++) {
                    JSONObject note = notes.optJSONObject(i);
                    if (note != null) {
                        details.append("\n")
                                .append(note.optString("nome_criterio", note.optString("criterio")))
                                .append(": ")
                                .append(note.optInt("pontuacao"))
                                .append("/10");
                    }
                }
            }
            return new String[]{details.toString()};
        }
        return new String[]{
                nonEmpty(item.optString("email"), "E-mail não informado."),
                "Perfil: " + profileName(item.optString("perfil")),
                "Status: " + (item.optBoolean("ativo") ? "Ativo" : "Inativo")
        };
    }

    private void addCard(LinearLayout parent, String title, String[] details) {
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(16), dp(14), dp(16), dp(14));
        GradientDrawable background = new GradientDrawable();
        background.setColor(Color.WHITE);
        background.setCornerRadius(dp(14));
        background.setStroke(dp(1), Color.rgb(233, 229, 238));
        card.setBackground(background);

        TextView heading = text(title, 18, TEXT, true);
        card.addView(heading);
        for (String detail : details) {
            if (detail != null && !detail.trim().isEmpty()) {
                TextView line = text(detail, 14, MUTED, false);
                addViewWithSpace(card, line, 7);
            }
        }
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        );
        params.setMargins(0, dp(7), 0, dp(7));
        parent.addView(card, params);
    }

    private String names(JSONArray people) {
        if (people == null || people.length() == 0) return "Nenhum participante listado.";
        StringBuilder names = new StringBuilder();
        for (int i = 0; i < people.length(); i++) {
            JSONObject person = people.optJSONObject(i);
            String name = person == null ? "" : person.optString("nome");
            if (!name.isEmpty()) {
                if (names.length() > 0) names.append(", ");
                names.append(name);
            }
        }
        return names.length() == 0 ? "Nenhum participante listado." : names.toString();
    }

    private String count(JSONArray items) {
        return String.valueOf(items == null ? 0 : items.length());
    }

    private String formatDate(String value) {
        if (value == null || value.isEmpty()) return "Não informada";
        if (value.length() >= 10 && value.charAt(4) == '-' && value.charAt(7) == '-') {
            return value.substring(8, 10) + "/" + value.substring(5, 7) + "/" + value.substring(0, 4);
        }
        return value;
    }

    private String profileName(String profile) {
        if ("admin".equals(profile)) return "Administrador";
        if ("professor".equals(profile)) return "Professor";
        if ("aluno".equals(profile)) return "Aluno";
        return "Usuário";
    }

    private String nonEmpty(String value, String fallback) {
        return value == null || value.trim().isEmpty() ? fallback : value;
    }

    private LinearLayout createRoot() {
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setBackgroundColor(BACKGROUND);
        return layout;
    }

    private EditText input(String hint, int inputType) {
        EditText field = new EditText(this);
        field.setSingleLine(true);
        field.setHint(hint);
        field.setTextSize(16);
        field.setInputType(inputType);
        field.setPadding(dp(12), dp(10), dp(12), dp(10));
        return field;
    }

    private TextView label(String value) {
        TextView view = text(value, 14, TEXT, true);
        view.setPadding(0, dp(18), 0, dp(4));
        return view;
    }

    private TextView text(String value, int size, int color, boolean bold) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        if (bold) view.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        return view;
    }

    private Button button(String value) {
        Button button = new Button(this);
        button.setText(value);
        button.setAllCaps(false);
        button.setTextColor(Color.WHITE);
        button.setBackgroundTintList(ColorStateList.valueOf(PURPLE));
        return button;
    }

    private void addViewWithSpace(LinearLayout parent, View child, int topDp) {
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        );
        params.topMargin = dp(topDp);
        parent.addView(child, params);
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void setMessage(String value) {
        if (messageView != null) messageView.setText(value);
    }

    private void setMessageForApp(String value) {
        if (root == null) return;
        if (appMessageView == null) {
            appMessageView = text(value, 14, MUTED, false);
            appMessageView.setPadding(dp(18), dp(6), dp(18), dp(6));
            root.addView(appMessageView, 1);
        } else {
            appMessageView.setText(value);
        }
    }

    private void setBusy(Button button, boolean busy) {
        button.setEnabled(!busy);
    }

    private String readableError(Exception error) {
        String message = error.getMessage();
        return message == null || message.trim().isEmpty()
                ? "Ocorreu um erro ao acessar os dados."
                : message;
    }

    private void showFatal(String message) {
        TextView error = text(message, 17, Color.rgb(174, 45, 54), false);
        error.setPadding(dp(24), dp(32), dp(24), dp(24));
        setContentView(error);
    }
}
