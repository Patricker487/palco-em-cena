package br.com.palcoemcena.mobile;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.Locale;

import javax.crypto.Cipher;
import javax.crypto.SecretKey;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;

final class SecureStore {
    private static final String PREFERENCES = "palco_mobile";
    private static final String KEY_ALIAS = "palco_mobile_cache_v1";
    private static final String SESSION_KEY = "encrypted_session";
    private static final String CACHE_KEY_PREFIX = "encrypted_cache_";
    private static final int ITERATIONS = 210000;
    private static final int SALT_BYTES = 16;
    private static final int HASH_BITS = 256;

    private final SharedPreferences preferences;

    SecureStore(Context context) {
        preferences = context.getSharedPreferences(PREFERENCES, Context.MODE_PRIVATE);
    }

    boolean hasCache() {
        for (String key : preferences.getAll().keySet()) {
            if (key.startsWith(CACHE_KEY_PREFIX)) return true;
        }
        return false;
    }

    void saveSession(JSONObject user, String token) throws IOException {
        try {
            JSONObject session = new JSONObject();
            session.put("usuario", user);
            session.put("token", token == null ? JSONObject.NULL : token);
            String encrypted = encode(encrypt(
                    session.toString().getBytes(StandardCharsets.UTF_8)
            ));
            if (!preferences.edit().putString(SESSION_KEY, encrypted).commit()) {
                throw new IOException("Não foi possível salvar a sessão local.");
            }
        } catch (JSONException | GeneralSecurityException error) {
            throw new IOException("Não foi possível proteger a sessão local.", error);
        }
    }

    JSONObject loadSession() throws IOException {
        String stored = preferences.getString(SESSION_KEY, null);
        if (stored == null) {
            return null;
        }
        try {
            JSONObject session = new JSONObject(
                    new String(decrypt(decode(stored)), StandardCharsets.UTF_8)
            );
            JSONObject user = session.optJSONObject("usuario");
            if (user == null || user.opt("id") == null) {
                throw new IOException("A sessão local não contém um usuário válido.");
            }
            return session;
        } catch (JSONException | GeneralSecurityException | IllegalArgumentException error) {
            throw new IOException("A sessão local não pôde ser restaurada com segurança.", error);
        }
    }

    void clearSession() throws IOException {
        if (!preferences.edit().remove(SESSION_KEY).commit()) {
            throw new IOException("Não foi possível encerrar a sessão local.");
        }
    }

    void saveCache(String email, String password, JSONObject user, JSONObject data, String syncedAt)
            throws IOException {
        try {
            byte[] salt = new byte[SALT_BYTES];
            new SecureRandom().nextBytes(salt);
            JSONObject cache = new JSONObject();
            cache.put("email", email.trim().toLowerCase(Locale.ROOT));
            cache.put("salt", encode(salt));
            cache.put("password_hash", encode(passwordHash(password, salt)));
            cache.put("iterations", ITERATIONS);
            cache.put("usuario", user);
            cache.put("dados", data);
            cache.put("sincronizado_em", syncedAt);
            writeCache(cache);
        } catch (JSONException | GeneralSecurityException error) {
            throw new IOException("Não foi possível proteger os dados locais.", error);
        }
    }

    void updateCache(String email, JSONObject user, JSONObject data, String syncedAt)
            throws IOException {
        JSONObject existing = loadCacheForEmail(email);
        if (existing == null) {
            throw new IOException("Não existe uma conta local para atualizar o cache.");
        }
        try {
            JSONObject cache = new JSONObject();
            cache.put("email", existing.getString("email"));
            cache.put("salt", existing.getString("salt"));
            cache.put("password_hash", existing.getString("password_hash"));
            cache.put("iterations", existing.getInt("iterations"));
            cache.put("usuario", user);
            cache.put("dados", data);
            cache.put("sincronizado_em", syncedAt);
            writeCache(cache);
        } catch (JSONException | GeneralSecurityException error) {
            throw new IOException("Não foi possível proteger os dados locais.", error);
        }
    }

    JSONObject loadCacheForEmail(String email) throws IOException {
        final String stored;
        try {
            stored = preferences.getString(cacheKey(email), null);
        } catch (GeneralSecurityException error) {
            throw new IOException("Não foi possível localizar o cache da conta.", error);
        }
        if (stored == null) {
            return null;
        }
        try {
            JSONObject cache = new JSONObject(
                    new String(decrypt(decode(stored)), StandardCharsets.UTF_8)
            );
            String cachedEmail = cache.optString("email").trim().toLowerCase(Locale.ROOT);
            return cachedEmail.equals(email.trim().toLowerCase(Locale.ROOT)) ? cache : null;
        } catch (JSONException | GeneralSecurityException | IllegalArgumentException error) {
            throw new IOException("O cache local não pôde ser lido com segurança.", error);
        }
    }

    boolean verifyPassword(JSONObject cache, String password) throws IOException {
        try {
            byte[] salt = decode(cache.getString("salt"));
            byte[] expected = decode(cache.getString("password_hash"));
            int iterations = cache.getInt("iterations");
            byte[] actual = passwordHash(password, salt, iterations);
            try {
                return MessageDigest.isEqual(expected, actual);
            } finally {
                Arrays.fill(actual, (byte) 0);
            }
        } catch (JSONException | GeneralSecurityException | IllegalArgumentException error) {
            throw new IOException("Não foi possível validar a conta local.", error);
        }
    }

    private byte[] passwordHash(String password, byte[] salt) throws GeneralSecurityException {
        return passwordHash(password, salt, ITERATIONS);
    }

    private byte[] passwordHash(String password, byte[] salt, int iterations)
            throws GeneralSecurityException {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, iterations, HASH_BITS);
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                    .generateSecret(spec)
                    .getEncoded();
        } finally {
            spec.clearPassword();
        }
    }

    private byte[] encrypt(byte[] plaintext) throws GeneralSecurityException {
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey());
        byte[] ciphertext = cipher.doFinal(plaintext);
        byte[] result = new byte[cipher.getIV().length + ciphertext.length];
        System.arraycopy(cipher.getIV(), 0, result, 0, cipher.getIV().length);
        System.arraycopy(ciphertext, 0, result, cipher.getIV().length, ciphertext.length);
        return result;
    }

    private byte[] decrypt(byte[] value) throws GeneralSecurityException {
        if (value.length <= 12) {
            throw new GeneralSecurityException("Cache criptografado incompleto.");
        }
        byte[] iv = Arrays.copyOfRange(value, 0, 12);
        byte[] ciphertext = Arrays.copyOfRange(value, 12, value.length);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE, getOrCreateKey(), new GCMParameterSpec(128, iv));
        return cipher.doFinal(ciphertext);
    }

    private void writeCache(JSONObject cache) throws GeneralSecurityException, JSONException, IOException {
        String email = cache.optString("email").trim().toLowerCase(Locale.ROOT);
        if (email.isEmpty()) {
            throw new IOException("O cache local precisa estar associado a uma conta.");
        }
        byte[] encrypted = encrypt(cache.toString().getBytes(StandardCharsets.UTF_8));
        String value = encode(encrypted);
        if (!preferences.edit().putString(cacheKey(email), value).commit()) {
            throw new IOException("Não foi possível salvar o cache local.");
        }
    }

    private String cacheKey(String email) throws GeneralSecurityException {
        byte[] digest = MessageDigest.getInstance("SHA-256")
                .digest(email.trim().toLowerCase(Locale.ROOT).getBytes(StandardCharsets.UTF_8));
        return CACHE_KEY_PREFIX + Base64.encodeToString(
                digest,
                Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING
        );
    }

    private SecretKey getOrCreateKey() throws GeneralSecurityException {
        KeyStore keyStore = KeyStore.getInstance("AndroidKeyStore");
        try {
            keyStore.load(null);
        } catch (IOException error) {
            throw new GeneralSecurityException("Não foi possível acessar o armazenamento seguro.", error);
        }
        java.security.Key existing = keyStore.getKey(KEY_ALIAS, null);
        if (existing instanceof SecretKey) {
            return (SecretKey) existing;
        }

        KeyGenParameterSpec spec = new KeyGenParameterSpec.Builder(
                KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT
        )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build();
        javax.crypto.KeyGenerator generator = javax.crypto.KeyGenerator.getInstance(
                KeyProperties.KEY_ALGORITHM_AES,
                "AndroidKeyStore"
        );
        generator.init(spec);
        return generator.generateKey();
    }

    private String encode(byte[] bytes) {
        return Base64.encodeToString(bytes, Base64.NO_WRAP);
    }

    private byte[] decode(String value) {
        return Base64.decode(value, Base64.NO_WRAP);
    }
}
