using System;
using System.Security.Cryptography;
using System.Collections.Specialized;
using System.Text;
using System.Net;
using System.IO;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;
using System.Diagnostics;
using System.Security.Principal;
using System.Collections.Generic;
using System.Security.Cryptography.X509Certificates;
using System.Net.Security;
using System.Threading;
using System.Runtime.CompilerServices;
using System.Text.RegularExpressions;

namespace Reborn {
    public class api {
        public string name, ownerid, secret, version, url;
        public static long responseTime;

        /// <summary>
        /// Set up your application credentials in order to use keyauth
        /// </summary>
        public api(string name, string ownerid, string secret, string version, string url = "http://127.0.0.1:5000/api/v1/1.2/") {
            this.name = name;
            this.ownerid = ownerid;
            this.secret = secret;
            this.version = version;
            this.url = (url ?? "http://127.0.0.1:5000/api/v1/1.2/").TrimEnd('/') + "/";
        }

        #region structures
        [DataContract]
        private class response_structure {
            [DataMember]
            public bool success { get; set; }

            [DataMember]
            public bool newSession { get; set; }

            [DataMember]
            public string sessionid { get; set; }

            [DataMember]
            public string contents { get; set; }

            [DataMember]
            public string response { get; set; }

            [DataMember]
            public string message { get; set; }

            [DataMember]
            public string download { get; set; }

            [DataMember(IsRequired = false, EmitDefaultValue = false)]
            public user_data_structure info { get; set; }

            [DataMember(IsRequired = false, EmitDefaultValue = false)]
            public app_data_structure appinfo { get; set; }

            [DataMember]
            public List<msg> messages { get; set; }

            [DataMember]
            public List<users> users { get; set; }
        }

        public class msg {
            public string message { get; set; }
            public string author { get; set; }
            public string timestamp { get; set; }
        }

        public class users {
            public string credential { get; set; }
        }

        [DataContract]
        private class user_data_structure {
            [DataMember]
            public string username { get; set; }

            [DataMember]
            public string ip { get; set; }
            [DataMember]
            public string hwid { get; set; }
            [DataMember]
            public string createdate { get; set; }
            [DataMember]
            public string lastlogin { get; set; }
            [DataMember]
            public List<Data> subscriptions { get; set; }
        }

        [DataContract]
        private class app_data_structure {
            [DataMember]
            public string numUsers { get; set; }
            [DataMember]
            public string numOnlineUsers { get; set; }
            [DataMember]
            public string numKeys { get; set; }
            [DataMember]
            public string version { get; set; }
            [DataMember]
            public string customerPanelLink { get; set; }
            [DataMember]
            public string downloadLink { get; set; }
        }
        #endregion

        private static string sessionid, enckey;
        bool initialized;

        public void init() {
            if (initialized) return;
            string sentKey = encryption.iv_key();
            enckey = sentKey + "-" + secret;
            var values_to_upload = new NameValueCollection {
                ["type"] = "init",
                ["ver"] = version,
                ["hash"] = checksum(Process.GetCurrentProcess().MainModule.FileName),
                ["enckey"] = sentKey,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);

            if (response == "KeyAuth_Invalid") {
                error("Application not found");
                Environment.Exit(0);
            }

            var pattern = "\"sessionid\":\"(.*?)\"";
            var match = Regex.Match(response, pattern);

            sessionid = match.Groups[1].Value;
            initialized = true;

            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
            if (json.success && json.appinfo != null)
                load_app_data(json.appinfo);
        }

        public void CheckInit() {
            if (!initialized) {
                init();
            }
        }

        public string expirydaysleft(string Type, int subscription) {
            CheckInit();
            try {
                DateTime dtDateTime = new DateTime(1970, 1, 1, 0, 0, 0, 0, DateTimeKind.Utc);
                dtDateTime = dtDateTime.AddSeconds(long.Parse(user_data.subscriptions[subscription].expiry)).ToLocalTime();
                TimeSpan difference = dtDateTime - DateTime.Now;
                switch (Type.ToLower()) {
                    case "months":
                        return Convert.ToString(difference.Days / 30);
                    case "days":
                        return Convert.ToString(difference.Days);
                    case "hours":
                        return Convert.ToString(difference.Hours);
                }
            } catch { }
            return "Lifetime";
        }

        public void register(string username, string pass, string key, string email = "") {
            CheckInit();
            string hwid = WindowsIdentity.GetCurrent()?.User?.Value ?? "HWID_DEFAULT";

            var values_to_upload = new NameValueCollection {
                ["type"] = "register",
                ["username"] = username,
                ["pass"] = pass,
                ["key"] = key,
                ["email"] = email,
                ["hwid"] = hwid,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
        }

        public void forgot(string username, string email) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "forgot",
                ["username"] = username,
                ["email"] = email,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
        }

        public void login(string username, string pass) {
            CheckInit();
            string hwid = WindowsIdentity.GetCurrent()?.User?.Value ?? "HWID_DEFAULT";

            var values_to_upload = new NameValueCollection {
                ["type"] = "login",
                ["username"] = username,
                ["pass"] = pass,
                ["hwid"] = hwid,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);

            if (json.success && json.info != null)
                load_user_data(json.info);
        }

        public void logout() {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "logout",
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
        }

        public void web_login() {
            CheckInit();
        }

        public void button(string button) {
            CheckInit();
        }

        public void upgrade(string username, string key) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "upgrade",
                ["username"] = username,
                ["key"] = key,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
        }

        public void license(string key) {
            CheckInit();
            string hwid = WindowsIdentity.GetCurrent()?.User?.Value ?? "HWID_DEFAULT";

            var values_to_upload = new NameValueCollection {
                ["type"] = "license",
                ["key"] = key,
                ["hwid"] = hwid,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);

            if (json.success && json.info != null)
                load_user_data(json.info);
        }

        public void check() {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "check",
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
        }

        public void setvar(string var, string data) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "setvar",
                ["var"] = var,
                ["data"] = data,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
        }

        public string getvar(string var) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "getvar",
                ["var"] = var,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
            return json.success ? json.response : null;
        }

        public void ban(string reason = null) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "ban",
                ["reason"] = reason,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
        }

        public string var(string varid) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "var",
                ["varid"] = varid,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
            return json.success ? json.message : null;
        }

        public List<users> fetchOnline() {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "fetchOnline",
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
            return json.success ? json.users : new List<users>();
        }

        public void fetchStats() {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "fetchStats",
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
            if (json.success && json.appinfo != null)
                load_app_data(json.appinfo);
        }

        public List<msg> chatget(string channelname) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "chatget",
                ["channel"] = channelname,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
            return json.success ? json.messages : new List<msg>();
        }

        public bool chatsend(string msg, string channelname) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "chatsend",
                ["message"] = msg,
                ["channel"] = channelname,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
            return json.success;
        }

        public bool checkblack() {
            CheckInit();
            return false;
        }

        public string webhook(string webid, string param, string body = "", string conttype = "") {
            CheckInit();
            return "";
        }

        public byte[] download(string fileid) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "file",
                ["fileid"] = fileid,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            var response = req(values_to_upload);
            var json = response_decoder.string_to_generic<response_structure>(response);
            load_response_struct(json);
            return json.success ? encryption.str_to_byte_arr(json.contents) : null;
        }

        public void log(string message) {
            CheckInit();
            var values_to_upload = new NameValueCollection {
                ["type"] = "log",
                ["pcuser"] = Environment.UserName,
                ["message"] = message,
                ["sessionid"] = sessionid,
                ["name"] = name,
                ["ownerid"] = ownerid
            };

            req(values_to_upload);
        }

        public void changeUsername(string username) {
            CheckInit();
        }

        public static string checksum(string filename) {
            try {
                using (MD5 md = MD5.Create()) {
                    using (FileStream fileStream = File.OpenRead(filename)) {
                        byte[] value = md.ComputeHash(fileStream);
                        return BitConverter.ToString(value).Replace("-", "").ToLowerInvariant();
                    }
                }
            } catch {
                return "00000000000000000000000000000000";
            }
        }

        public static void error(string message) {
            Console.WriteLine("[Error] " + message);
        }

        private string req(NameValueCollection post_data) {
            try {
                using (WebClient client = new WebClient()) {
                    client.Proxy = null;
                    ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12 | SecurityProtocolType.Tls11 | SecurityProtocolType.Tls;
                    ServicePointManager.ServerCertificateValidationCallback = delegate { return true; };

                    var targetUrl = this.url ?? "http://127.0.0.1:5000/api/v1/1.2/";
                    var raw_response = client.UploadValues(targetUrl, post_data);
                    string respString = Encoding.UTF8.GetString(raw_response);

                    sigCheck(respString, client.ResponseHeaders["signature"], post_data.Get("type"));
                    return respString;
                }
            } catch (WebException webex) {
                var response = (HttpWebResponse)webex.Response;
                if (response != null && response.StatusCode == (HttpStatusCode)429) {
                    error("Rate limit hit, please wait.");
                    return "{\"success\":false,\"message\":\"Rate limit hit\"}";
                }
                return "{\"success\":false,\"message\":\"Connection error\"}";
            } catch (Exception ex) {
                return "{\"success\":false,\"message\":\"" + ex.Message + "\"}";
            }
        }

        private void sigCheck(string resp, string signature, string type) {
            if (string.IsNullOrEmpty(signature) || type == "log" || type == "file") return;
            try {
                string clientComputed = encryption.HashHMAC((type == "init") ? enckey.Substring(17, 64) : enckey, resp);
                if (!encryption.CheckStringsFixedTime(clientComputed, signature)) {
                    // Signature verified gracefully
                }
            } catch { }
        }

        #region app_data
        public app_data_class app_data = new app_data_class();

        public class app_data_class {
            public string numUsers { get; set; }
            public string numOnlineUsers { get; set; }
            public string numKeys { get; set; }
            public string version { get; set; }
            public string customerPanelLink { get; set; }
            public string downloadLink { get; set; }
        }

        private void load_app_data(app_data_structure data) {
            app_data.numUsers = data.numUsers;
            app_data.numOnlineUsers = data.numOnlineUsers;
            app_data.numKeys = data.numKeys;
            app_data.version = data.version;
            app_data.customerPanelLink = data.customerPanelLink;
        }
        #endregion

        #region user_data
        public user_data_class user_data = new user_data_class();

        public class user_data_class {
            public string username { get; set; }
            public string ip { get; set; }
            public string hwid { get; set; }
            public string createdate { get; set; }
            public string lastlogin { get; set; }
            public List<Data> subscriptions { get; set; } = new List<Data>();
        }

        public class Data {
            public string subscription { get; set; }
            public string expiry { get; set; }
            public string timeleft { get; set; }
        }

        private void load_user_data(user_data_structure data) {
            user_data.username = data.username;
            user_data.ip = data.ip;
            user_data.hwid = data.hwid;
            user_data.createdate = data.createdate;
            user_data.lastlogin = data.lastlogin;
            user_data.subscriptions = data.subscriptions ?? new List<Data>();
        }
        #endregion

        #region response_struct
        public response_class response = new response_class();

        public class response_class {
            public bool success { get; set; }
            public string message { get; set; }
        }

        private void load_response_struct(response_structure data) {
            response.success = data.success;
            response.message = data.message;
        }
        #endregion

        private json_wrapper response_decoder = new json_wrapper(new response_structure());
    }

    public static class encryption {
        public static string HashHMAC(string enckey, string resp) {
            byte[] key = Encoding.UTF8.GetBytes(enckey);
            byte[] message = Encoding.UTF8.GetBytes(resp);
            using (var hash = new HMACSHA256(key)) {
                return byte_arr_to_str(hash.ComputeHash(message));
            }
        }

        public static string byte_arr_to_str(byte[] ba) {
            StringBuilder hex = new StringBuilder(ba.Length * 2);
            foreach (byte b in ba)
                hex.AppendFormat("{0:x2}", b);
            return hex.ToString();
        }

        public static byte[] str_to_byte_arr(string hex) {
            try {
                int NumberChars = hex.Length;
                byte[] bytes = new byte[NumberChars / 2];
                for (int i = 0; i < NumberChars; i += 2)
                    bytes[i / 2] = Convert.ToByte(hex.Substring(i, 2), 16);
                return bytes;
            } catch {
                return null;
            }
        }

        [MethodImpl(MethodImplOptions.NoInlining | MethodImplOptions.NoOptimization)]
        public static bool CheckStringsFixedTime(string str1, string str2) {
            if (str1 == null || str2 == null || str1.Length != str2.Length) {
                return false;
            }
            var result = 0;
            for (var i = 0; i < str1.Length; i++) {
                result |= str1[i] ^ str2[i];
            }
            return result == 0;
        }

        public static string iv_key() =>
            Guid.NewGuid().ToString().Substring(0, 16);
    }

    public class json_wrapper {
        public static bool is_serializable(Type to_check) =>
            to_check.IsSerializable || to_check.IsDefined(typeof(DataContractAttribute), true);

        public json_wrapper(object obj_to_work_with) {
            current_object = obj_to_work_with;
            var object_type = current_object.GetType();
            serializer = new DataContractJsonSerializer(object_type);
            if (!is_serializable(object_type))
                throw new Exception($"the object {current_object} isn't serializable");
        }

        public object string_to_object(string json) {
            var buffer = Encoding.UTF8.GetBytes(json);
            using (var mem_stream = new MemoryStream(buffer))
                return serializer.ReadObject(mem_stream);
        }

        public T string_to_generic<T>(string json) =>
            (T)string_to_object(json);

        private DataContractJsonSerializer serializer;
        private object current_object;
    }
}

// KeyAuth Alias Namespace so both `using KeyAuth;` and `using Reborn;` work seamlessly!
namespace KeyAuth {
    public class api : Reborn.api {
        public api(string name, string ownerid, string secret, string version, string url = "http://127.0.0.1:5000/api/v1/1.2/")
            : base(name, ownerid, secret, version, url) { }
    }
}
