#pragma once
#include <string>
#include <iostream>
#include <sstream>
#include <vector>

#if defined(_WIN32) || defined(_WIN64)
#include <windows.h>
#include <wininet.h>
#pragma comment(lib, "wininet.lib")
#endif

namespace SumXAuthSDK {

    struct UserData {
        std::string username;
        std::string expiry;
        std::string subscription;
        int level;
        std::string hwid;
        std::string ip;
    };

    class SumXAuth {
    public:
        std::string app_name;
        std::string app_id;
        std::string secret;
        std::string version;
        std::string api_url;
        std::string session_id;
        std::string hwid;
        bool is_initialized;
        bool is_logged_in;
        UserData user;

        SumXAuth(std::string name, std::string appId, std::string appSecret, std::string appVer, std::string url = "http://127.0.0.1:5000/api/v1")
            : app_name(name), app_id(appId), secret(appSecret), version(appVer), api_url(url), is_initialized(false), is_logged_in(false) {
            hwid = get_hwid();
        }

        static std::string get_hwid() {
#if defined(_WIN32) || defined(_WIN64)
            HW_PROFILE_INFO hwProfileInfo;
            if (GetCurrentHwProfile(&hwProfileInfo)) {
                return std::string(hwProfileInfo.szHwProfileGuid);
            }
#endif
            return "HWID_CPP_FALLBACK_DEFAULT";
        }

        bool init() {
            std::string payload = "{\"app_id\":\"" + app_id + "\",\"secret\":\"" + secret + "\",\"version\":\"" + version + "\",\"hwid\":\"" + hwid + "\"}";
            std::string response = http_post("init", payload);
            if (response.find("\"success\":true") != std::string::npos) {
                session_id = extract_json_value(response, "session_id");
                is_initialized = true;
                return true;
            }
            return false;
        }

        bool login(const std::string& username, const std::string& password) {
            if (!is_initialized) return false;
            std::string payload = "{\"session_id\":\"" + session_id + "\",\"username\":\"" + username + "\",\"password\":\"" + password + "\",\"hwid\":\"" + hwid + "\"}";
            std::string response = http_post("login", payload);
            return handle_auth_response(response, username);
        }

        bool register_user(const std::string& username, const std::string& password, const std::string& key) {
            if (!is_initialized) return false;
            std::string payload = "{\"session_id\":\"" + session_id + "\",\"username\":\"" + username + "\",\"password\":\"" + password + "\",\"key\":\"" + key + "\",\"hwid\":\"" + hwid + "\"}";
            std::string response = http_post("register", payload);
            return handle_auth_response(response, username);
        }

        bool license(const std::string& key) {
            if (!is_initialized) return false;
            std::string payload = "{\"session_id\":\"" + session_id + "\",\"key\":\"" + key + "\",\"hwid\":\"" + hwid + "\"}";
            std::string response = http_post("license", payload);
            return handle_auth_response(response, key);
        }

        std::string get_var(const std::string& var_name) {
            if (!is_logged_in) return "";
            std::string payload = "{\"session_id\":\"" + session_id + "\",\"var_id\":\"" + var_name + "\"}";
            std::string response = http_post("var", payload);
            return extract_json_value(response, "response");
        }

        void log(const std::string& message) {
            if (!is_initialized) return;
            std::string payload = "{\"session_id\":\"" + session_id + "\",\"message\":\"" + message + "\"}";
            http_post("log", payload);
        }

    private:
        std::string http_post(const std::string& endpoint, const std::string& json_body) {
#if defined(_WIN32) || defined(_WIN64)
            HINTERNET hInternet = InternetOpenA("SumXAuth-Client", INTERNET_OPEN_TYPE_DIRECT, NULL, NULL, 0);
            if (!hInternet) return "{\"success\":false}";

            std::string full_url = api_url + "/" + endpoint;
            URL_COMPONENTSA urlComp;
            char host[256] = {0};
            char path[512] = {0};

            ZeroMemory(&urlComp, sizeof(urlComp));
            urlComp.dwStructSize = sizeof(urlComp);
            urlComp.lpszHostName = host;
            urlComp.dwHostNameLength = sizeof(host);
            urlComp.lpszUrlPath = path;
            urlComp.dwUrlPathLength = sizeof(path);

            InternetCrackUrlA(full_url.c_str(), (DWORD)full_url.length(), 0, &urlComp);

            HINTERNET hConnect = InternetConnectA(hInternet, host, urlComp.nPort, NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
            if (!hConnect) { InternetCloseHandle(hInternet); return "{\"success\":false}"; }

            DWORD flags = (urlComp.nScheme == INTERNET_SCHEME_HTTPS) ? (INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD | INTERNET_FLAG_NO_CACHE_WRITE) : (INTERNET_FLAG_RELOAD | INTERNET_FLAG_NO_CACHE_WRITE);
            HINTERNET hRequest = HttpOpenRequestA(hConnect, "POST", path, NULL, NULL, NULL, flags, 0);
            if (!hRequest) { InternetCloseHandle(hConnect); InternetCloseHandle(hInternet); return "{\"success\":false}"; }

            std::string headers = "Content-Type: application/json\r\n";
            HttpSendRequestA(hRequest, headers.c_str(), (DWORD)headers.length(), (LPVOID)json_body.c_str(), (DWORD)json_body.length());

            std::string response;
            char buffer[4096];
            DWORD bytesRead = 0;
            while (InternetReadFile(hRequest, buffer, sizeof(buffer) - 1, &bytesRead) && bytesRead > 0) {
                buffer[bytesRead] = '\0';
                response += buffer;
            }

            InternetCloseHandle(hRequest);
            InternetCloseHandle(hConnect);
            InternetCloseHandle(hInternet);
            return response;
#else
            return "{\"success\":false,\"message\":\"Non-windows platform - use libcurl\"}";
#endif
        }

        std::string extract_json_value(const std::string& json, const std::string& key) {
            std::string pattern = "\"" + key + "\":";
            size_t pos = json.find(pattern);
            if (pos == std::string::npos) return "";
            pos += pattern.length();
            while (pos < json.length() && (json[pos] == ' ' || json[pos] == '\"')) pos++;
            size_t end = pos;
            char delim = (json[pos - 1] == '\"') ? '\"' : ',';
            while (end < json.length() && json[end] != delim && json[end] != '}' && json[end] != ']') end++;
            return json.substr(pos, end - pos);
        }

        bool handle_auth_response(const std::string& response, const std::string& default_user) {
            if (response.find("\"success\":true") != std::string::npos) {
                is_logged_in = true;
                user.username = extract_json_value(response, "username");
                if (user.username.empty()) user.username = default_user;
                user.expiry = extract_json_value(response, "expiry");
                user.subscription = extract_json_value(response, "subscription");
                user.hwid = hwid;
                return true;
            }
            return false;
        }
    };

    typedef SumXAuth SumXAuth;
}
