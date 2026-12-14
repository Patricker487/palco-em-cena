package br.com.palcoemcena.mobile;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.net.URL;
import java.nio.charset.StandardCharsets;

final class ApiClient {
    private static final int TIMEOUT_MILLIS = 15000;

    static final class ApiException extends IOException {
        private final int statusCode;

        ApiException(String message, int statusCode) {
            super(message);
            this.statusCode = statusCode;
        }

        int getStatusCode() {
            return statusCode;
        }
    }

    static String normalizeBaseUrl(String value) {
        String input = value == null ? "" : value.trim();
        final URI uri;
        try {
            uri = URI.create(input);
        } catch (IllegalArgumentException error) {
            throw new IllegalArgumentException("Informe um endereço de API válido.");
        }

        String scheme = uri.getScheme();
        if (scheme == null || (!scheme.equalsIgnoreCase("http")
                && !scheme.equalsIgnoreCase("https"))
                || uri.getHost() == null
                || uri.getUserInfo() != null
                || uri.getQuery() != null
                || uri.getFragment() != null) {
            throw new IllegalArgumentException(
                    "Use um endereço http:// ou https:// válido, sem usuário, consulta ou fragmento."
            );
        }

        String result = input;
        while (result.endsWith("/")) {
            result = result.substring(0, result.length() - 1);
        }
        return result;
    }

    JSONObject login(String baseUrl, String email, String password)
            throws IOException, JSONException {
        JSONObject body = new JSONObject();
        body.put("email", email);
        body.put("password", password);

        JSONObject response = request(
                baseUrl + "/api/v1/auth/login",
                "POST",
                body,
                null
        );
        if (response.optString("token").isEmpty()
                || response.optJSONObject("usuario") == null) {
            throw new IOException("A API não retornou os dados esperados do usuário.");
        }
        return response;
    }

    JSONObject synchronize(String baseUrl, String token) throws IOException, JSONException {
        JSONObject response = request(
                baseUrl + "/api/v1/sync",
                "GET",
                null,
                token
        );
        if (response.optJSONObject("dados") == null
                || response.optJSONObject("usuario") == null
                || response.optString("sincronizado_em").isEmpty()) {
            throw new IOException("A API não retornou os dados de sincronização esperados.");
        }
        return response;
    }

    JSONObject checkStatus(String baseUrl) throws IOException, JSONException {
        JSONObject response = request(
                baseUrl + "/api/v1/status",
                "GET",
                null,
                null
        );
        if (!"online".equals(response.optString("status"))) {
            throw new IOException("O endereço encontrado não corresponde ao servidor Palco em Cena.");
        }
        return response;
    }

    JSONObject requestApi(
            String baseUrl,
            String path,
            String method,
            JSONObject body,
            String token
    ) throws IOException, JSONException {
        return request(baseUrl + path, method, body, token);
    }

    private JSONObject request(String address, String method, JSONObject body, String token)
            throws IOException, JSONException {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(address).openConnection();
            connection.setRequestMethod(method);
            connection.setConnectTimeout(TIMEOUT_MILLIS);
            connection.setReadTimeout(TIMEOUT_MILLIS);
            connection.setRequestProperty("Accept", "application/json");
            if (token != null) {
                connection.setRequestProperty("Authorization", "Bearer " + token);
            }

            if (body != null) {
                connection.setDoOutput(true);
                connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                byte[] payload = body.toString().getBytes(StandardCharsets.UTF_8);
                try (OutputStream output = connection.getOutputStream()) {
                    output.write(payload);
                }
            }

            int status = connection.getResponseCode();
            InputStream responseStream = status >= 400
                    ? connection.getErrorStream()
                    : connection.getInputStream();
            String responseText = responseStream == null ? "" : readFully(responseStream);

            JSONObject response;
            try {
                response = responseText.isEmpty() ? new JSONObject() : new JSONObject(responseText);
            } catch (JSONException error) {
                throw new IOException("A API retornou uma resposta inválida.", error);
            }

            if (status < 200 || status >= 300) {
                String message = response.optString("erro");
                if (message.isEmpty()) {
                    message = "A API respondeu com o status " + status + ".";
                }
                throw new ApiException(message, status);
            }
            return response;
        } finally {
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    private String readFully(InputStream input) throws IOException {
        try (InputStream stream = input; ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096];
            int count;
            while ((count = stream.read(buffer)) != -1) {
                output.write(buffer, 0, count);
            }
            return new String(output.toByteArray(), StandardCharsets.UTF_8);
        }
    }
}
