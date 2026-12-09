package sdk.java;

import java.io.*;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/**
 * SUM X Xiter Auth Official Java SDK
 * Zero external dependencies required (Uses Java Standard Library HttpURLConnection).
 */
public class SumXAuth {
    public String appName;
    public String appId;
    public String secret;
    public String version;
    public String apiUrl;
    public String sessionId;
    public String hwid;
    
    public UserData user;
    public boolean isInitialized = false;
    public boolean isLoggedIn = false;

    public static class UserData {
        public String username;
        public String ip;
        public String hwid;
        public String expiry;
        public int level;
        public String subscription;
        public String rawResponse;
    }

    public SumXAuth(String appName, String appId, String secret, String version, String apiUrl) {
        this.appName = appName;
        this.appId = appId;
        this.secret = secret;
        this.version = version;
        this.apiUrl = apiUrl.replaceAll("/+$", "");
        this.hwid = getHWID();
    }

    public SumXAuth(String appName, String appId, String secret, String version) {
        this(appName, appId, secret, version, "http://127.0.0.1:5000/api/v1");
    }

    /**
     * Extracts machine HWID on Windows / Linux / Mac.
     */
    public static String getHWID() {
        try {
            String os = System.getProperty("os.name").toLowerCase();
            String rawId = "";

            if (os.contains("win")) {
                Process process = Runtime.getRuntime().exec(new String[]{"wmic", "csproduct", "get", "uuid"});
                BufferedReader reader = new BufferedReader(new InputStreamReader(process.getInputStream()));
                String line;
                while ((line = reader.readLine()) != null) {
                    line = line.trim();
                    if (!line.isEmpty() && !line.equalsIgnoreCase("uuid")) {
                        rawId = line;
                        break;
                    }
                }
            }
            if (rawId.isEmpty()) {
                rawId = System.getProperty("user.name") + ":" + System.getProperty("os.arch") + ":" + System.getenv("COMPUTERNAME");
            }

            MessageDigest md = MessageDigest.getInstance("SHA-256");
            byte[] hash = md.digest(rawId.getBytes(StandardCharsets.UTF_8));
            StringBuilder hexString = new StringBuilder();
            for (byte b : hash) {
                hexString.append(String.format("%02x", b));
            }
            return hexString.toString();
        } catch (Exception e) {
            return "HWID_FALLBACK_" + System.currentTimeMillis();
        }
    }

    /**
     * HTTP POST JSON Helper.
     */
    private String post(String endpoint, String jsonPayload) throws IOException {
        URL url = new URL(this.apiUrl + "/" + endpoint);
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setRequestMethod("POST");
        conn.setRequestProperty("Content-Type", "application/json; utf-8");
        conn.setRequestProperty("Accept", "application/json");
        conn.setDoOutput(true);
        conn.setConnectTimeout(10000);
        conn.setReadTimeout(10000);

        try (OutputStream os = conn.getOutputStream()) {
            byte[] input = jsonPayload.getBytes(StandardCharsets.UTF_8);
            os.write(input, 0, input.length);
        }

        int code = conn.getResponseCode();
        InputStream is = (code >= 200 && code < 300) ? conn.getInputStream() : conn.getErrorStream();
        if (is == null) return "{\"success\":false,\"message\":\"HTTP Error " + code + "\"}";

        try (BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8))) {
            StringBuilder response = new StringBuilder();
            String responseLine;
            while ((responseLine = br.readLine()) != null) {
                response.append(responseLine.trim());
            }
            return response.toString();
        }
    }

    /**
     * Helper to parse simple JSON values without heavy dependencies.
     */
    private String extractJson(String json, String key) {
        try {
            String pattern = "\"" + key + "\":";
            int start = json.indexOf(pattern);
            if (start == -1) return "";
            start += pattern.length();
            while (start < json.length() && (json.charAt(start) == ' ' || json.charAt(start) == '"')) {
                start++;
            }
            int end = start;
            char delimiter = json.charAt(start - 1) == '"' ? '"' : ',';
            while (end < json.length() && json.charAt(end) != delimiter && json.charAt(end) != '}' && json.charAt(end) != ']') {
                end++;
            }
            return json.substring(start, end).replace("\"", "").trim();
        } catch (Exception e) {
            return "";
        }
    }

    /**
     * Initialize connection with Auth Server.
     */
    public boolean init() {
        try {
            String payload = String.format("{\"app_id\":\"%s\",\"secret\":\"%s\",\"version\":\"%s\",\"hwid\":\"%s\"}",
                    appId, secret, version, hwid);
            String response = post("init", payload);
            if (response.contains("\"success\":true")) {
                this.sessionId = extractJson(response, "session_id");
                this.isInitialized = true;
                return true;
            } else {
                System.err.println("[SumXAuth Error] " + extractJson(response, "message"));
                return false;
            }
        } catch (Exception e) {
            System.err.println("[SumXAuth Connection Error] " + e.getMessage());
            return false;
        }
    }

    /**
     * Login with Username & Password.
     */
    public boolean login(String username, String password) {
        if (!isInitialized) {
            System.err.println("[SumXAuth] App not initialized. Call init() first.");
            return false;
        }
        try {
            String payload = String.format("{\"session_id\":\"%s\",\"username\":\"%s\",\"password\":\"%s\",\"hwid\":\"%s\"}",
                    sessionId, username, password, hwid);
            String response = post("login", payload);
            return handleAuthSuccess(response, username);
        } catch (Exception e) {
            System.err.println("[SumXAuth Login Error] " + e.getMessage());
            return false;
        }
    }

    /**
     * Register new user with License Key.
     */
    public boolean register(String username, String password, String key) {
        if (!isInitialized) {
            System.err.println("[SumXAuth] App not initialized. Call init() first.");
            return false;
        }
        try {
            String payload = String.format("{\"session_id\":\"%s\",\"username\":\"%s\",\"password\":\"%s\",\"key\":\"%s\",\"hwid\":\"%s\"}",
                    sessionId, username, password, key, hwid);
            String response = post("register", payload);
            return handleAuthSuccess(response, username);
        } catch (Exception e) {
            System.err.println("[SumXAuth Register Error] " + e.getMessage());
            return false;
        }
    }

    /**
     * Authenticate directly with License Key only.
     */
    public boolean license(String key) {
        if (!isInitialized) {
            System.err.println("[SumXAuth] App not initialized. Call init() first.");
            return false;
        }
        try {
            String payload = String.format("{\"session_id\":\"%s\",\"key\":\"%s\",\"hwid\":\"%s\"}",
                    sessionId, key, hwid);
            String response = post("license", payload);
            return handleAuthSuccess(response, key);
        } catch (Exception e) {
            System.err.println("[SumXAuth License Error] " + e.getMessage());
            return false;
        }
    }

    /**
     * Fetch protected server variable.
     */
    public String getVar(String varName) {
        if (!isLoggedIn) {
            System.err.println("[SumXAuth] Login required to access server variables.");
            return "";
        }
        try {
            String payload = String.format("{\"session_id\":\"%s\",\"var_id\":\"%s\"}", sessionId, varName);
            String response = post("var", payload);
            if (response.contains("\"success\":true")) {
                return extractJson(response, "response");
            }
        } catch (Exception ignored) {}
        return "";
    }

    /**
     * Send client security/audit log to server.
     */
    public void log(String message) {
        if (!isInitialized) return;
        try {
            String payload = String.format("{\"session_id\":\"%s\",\"message\":\"%s\"}", sessionId, message);
            post("log", payload);
        } catch (Exception ignored) {}
    }

    private boolean handleAuthSuccess(String response, String userIdentifier) {
        if (response.contains("\"success\":true")) {
            this.isLoggedIn = true;
            this.user = new UserData();
            this.user.username = extractJson(response, "username");
            if (this.user.username.isEmpty()) this.user.username = userIdentifier;
            this.user.ip = extractJson(response, "ip");
            this.user.hwid = extractJson(response, "hwid");
            this.user.expiry = extractJson(response, "expiry");
            try {
                this.user.level = Integer.parseInt(extractJson(response, "level"));
            } catch (Exception e) {
                this.user.level = 1;
            }
            this.user.subscription = extractJson(response, "subscription");
            this.user.rawResponse = response;
            return true;
        } else {
            System.err.println("[SumXAuth Auth Failed] " + extractJson(response, "message"));
            return false;
        }
    }
}
