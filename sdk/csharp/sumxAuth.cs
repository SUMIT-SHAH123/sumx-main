using System;
using System.Diagnostics;
using System.IO;
using System.Management;
using System.Net.Http;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Threading.Tasks;

namespace SumXAuthSDK
{
    /// <summary>
    /// Official SUM X Xiter Auth C# .NET SDK
    /// Supports .NET Framework 4.7.2+, .NET Core 3.1, .NET 5/6/7/8+
    /// </summary>
    public class SumXAuth
    {
        public string Name { get; }
        public string AppId { get; }
        public string Secret { get; }
        public string Version { get; }
        public string ApiUrl { get; }
        public string SessionId { get; private set; }
        public string Hwid { get; }
        public bool Initialized { get; private set; }
        public bool LoggedIn { get; private set; }
        public string LastMessage { get; set; } = "";

        public ResponseInfo Response => new ResponseInfo { Success = LoggedIn, Message = LastMessage };

        public class ResponseInfo
        {
            public bool Success { get; set; }
            public string Message { get; set; }
        }

        public UserInfo User { get; private set; }

        public class UserInfo
        {
            public string Username { get; set; }
            public string Expiry { get; set; }
            public string Subscription { get; set; }
            public int Level { get; set; }
            public string Ip { get; set; }
            public string Hwid { get; set; }
        }

        private static readonly HttpClient client = new HttpClient();

        public SumXAuth(string name, string appId, string secret, string version = "1.0", string apiUrl = "http://127.0.0.1:5000/api/v1")
        {
            Name = name;
            AppId = appId;
            Secret = secret;
            Version = version;
            ApiUrl = apiUrl.TrimEnd('/');
            Hwid = GetMachineHwid();
        }

        public static string GetMachineHwid()
        {
            try
            {
                var process = new Process
                {
                    StartInfo = new ProcessStartInfo
                    {
                        FileName = "wmic",
                        Arguments = "csproduct get uuid",
                        UseShellExecute = false,
                        RedirectStandardOutput = true,
                        CreateNoWindow = true
                    }
                };
                process.Start();
                string output = process.StandardOutput.ReadToEnd();
                process.WaitForExit();

                string[] lines = output.Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries);
                if (lines.Length >= 2)
                {
                    return lines[1].Trim();
                }
            }
            catch { }

            string fallback = $"{Environment.MachineName}-{Environment.UserName}-{Environment.ProcessorCount}";
            using (var sha = SHA256.Create())
            {
                byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(fallback));
                return BitConverter.ToString(hash).Replace("-", "").ToLowerInvariant();
            }
        }

        private async Task<string> PostAsync(string endpoint, object payload)
        {
            string json = JsonSerializer.Serialize(payload);
            var content = new StringContent(json, Encoding.UTF8, "application/json");
            var response = await client.PostAsync($"{ApiUrl}/{endpoint}", content);
            return await response.Content.ReadAsStringAsync();
        }

        public async Task<bool> InitAsync()
        {
            try
            {
                var payload = new
                {
                    app_id = AppId,
                    secret = Secret,
                    version = Version,
                    hwid = Hwid
                };
                string res = await PostAsync("init", payload);
                using var doc = JsonDocument.Parse(res);

                if (doc.RootElement.TryGetProperty("message", out var msgElem))
                {
                    LastMessage = msgElem.GetString() ?? "";
                }

                if (doc.RootElement.TryGetProperty("success", out var successElem) && successElem.GetBoolean())
                {
                    SessionId = doc.RootElement.GetProperty("session_id").GetString();
                    Initialized = true;
                    return true;
                }
                return false;
            }
            catch (Exception ex)
            {
                LastMessage = "Init Error: " + ex.Message;
                Debug.WriteLine("[SumXAuth Error] " + ex.Message);
                return false;
            }
        }

        public bool Init() => InitAsync().GetAwaiter().GetResult();

        public async Task<bool> LoginAsync(string username, string password)
        {
            if (!Initialized)
            {
                LastMessage = "SumXAuth is not initialized. Please call Init() first.";
                return false;
            }
            try
            {
                var payload = new
                {
                    session_id = SessionId,
                    username = username,
                    password = password,
                    hwid = Hwid
                };
                string res = await PostAsync("login", payload);
                return ParseAuthResponse(res, username);
            }
            catch (Exception ex)
            {
                LastMessage = "Login Connection Error: " + ex.Message;
                return false;
            }
        }

        public bool Login(string username, string password) => LoginAsync(username, password).GetAwaiter().GetResult();

        public async Task<bool> RegisterAsync(string username, string password, string key)
        {
            if (!Initialized)
            {
                LastMessage = "SumXAuth is not initialized. Please call Init() first.";
                return false;
            }
            try
            {
                var payload = new
                {
                    session_id = SessionId,
                    username = username,
                    password = password,
                    key = key,
                    hwid = Hwid
                };
                string res = await PostAsync("register", payload);
                return ParseAuthResponse(res, username);
            }
            catch (Exception ex)
            {
                LastMessage = "Register Connection Error: " + ex.Message;
                return false;
            }
        }

        public bool Register(string username, string password, string key) => RegisterAsync(username, password, key).GetAwaiter().GetResult();

        public async Task<bool> LicenseAsync(string key)
        {
            if (!Initialized)
            {
                LastMessage = "SumXAuth is not initialized. Please call Init() first.";
                return false;
            }
            try
            {
                var payload = new
                {
                    session_id = SessionId,
                    key = key,
                    hwid = Hwid
                };
                string res = await PostAsync("license", payload);
                return ParseAuthResponse(res, key);
            }
            catch (Exception ex)
            {
                LastMessage = "License Connection Error: " + ex.Message;
                return false;
            }
        }

        public bool License(string key) => LicenseAsync(key).GetAwaiter().GetResult();

        public async Task<string> GetVarAsync(string varName)
        {
            if (!LoggedIn)
            {
                LastMessage = "You must be logged in to fetch variables.";
                return null;
            }
            try
            {
                var payload = new { session_id = SessionId, var_id = varName };
                string res = await PostAsync("var", payload);
                using var doc = JsonDocument.Parse(res);
                if (doc.RootElement.TryGetProperty("message", out var msgElem))
                {
                    LastMessage = msgElem.GetString() ?? "";
                }
                if (doc.RootElement.TryGetProperty("success", out var successElem) && successElem.GetBoolean())
                {
                    return doc.RootElement.GetProperty("response").GetString();
                }
            }
            catch (Exception ex)
            {
                LastMessage = "GetVar Error: " + ex.Message;
            }
            return null;
        }

        public string GetVar(string varName) => GetVarAsync(varName).GetAwaiter().GetResult();

        public async Task LogAsync(string message)
        {
            if (!Initialized) return;
            try
            {
                var payload = new { session_id = SessionId, message = message };
                await PostAsync("log", payload);
            }
            catch { }
        }

        public void Log(string message) => LogAsync(message).GetAwaiter().GetResult();

        private bool ParseAuthResponse(string json, string defaultUser)
        {
            try
            {
                using var doc = JsonDocument.Parse(json);
                if (doc.RootElement.TryGetProperty("message", out var msgElem))
                {
                    LastMessage = msgElem.GetString() ?? "";
                }

                if (doc.RootElement.TryGetProperty("success", out var successElem) && successElem.GetBoolean())
                {
                    LoggedIn = true;
                    User = new UserInfo
                    {
                        Username = doc.RootElement.TryGetProperty("info", out var info) && info.TryGetProperty("username", out var u) ? (u.GetString() ?? defaultUser) : defaultUser,
                        Expiry = doc.RootElement.TryGetProperty("info", out info) && info.TryGetProperty("expiry", out var exp) ? (exp.GetString() ?? "N/A") : "N/A",
                        Level = doc.RootElement.TryGetProperty("info", out info) && info.TryGetProperty("level", out var lvl) ? lvl.GetInt32() : 1,
                        Subscription = doc.RootElement.TryGetProperty("info", out info) && info.TryGetProperty("subscription", out var sub) ? (sub.GetString() ?? "Default") : "Default",
                        Hwid = Hwid
                    };
                    return true;
                }
                return false;
            }
            catch (Exception ex)
            {
                LastMessage = "Response Parse Error: " + ex.Message;
                return false;
            }
        }
    }
}
