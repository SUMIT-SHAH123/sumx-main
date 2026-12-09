/**
 * SUM X JavaScript / Node.js SDK
 */
class SUM X {
    constructor({ appId, secret, version = "1.0", apiUrl = "http://127.0.0.1:5000/api/v1" }) {
        this.appId = appId;
        this.secret = secret;
        this.version = version;
        this.apiUrl = apiUrl.replace(/\/$/, "");
        this.sessionId = null;
        this.userData = null;
    }

    async #request(endpoint, body) {
        const response = await fetch(`${this.apiUrl}/${endpoint}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body)
        });
        return await response.json();
    }

    async init() {
        const res = await this.#request("init", {
            app_id: this.appId,
            secret: this.secret,
            version: this.version
        });
        if (res.success) {
            this.sessionId = res.session_id;
        }
        return res;
    }

    async login(username, password) {
        const res = await this.#request("login", {
            session_id: this.sessionId,
            username,
            password
        });
        if (res.success) {
            this.userData = res.info;
        }
        return res;
    }

    async license(key) {
        const res = await this.#request("license", {
            session_id: this.sessionId,
            key
        });
        if (res.success) {
            this.userData = res.info;
        }
        return res;
    }

    async getVar(name) {
        const res = await this.#request("var", {
            session_id: this.sessionId,
            name
        });
        return res.success ? res.value : null;
    }
}

const SumXAuth = SUM X;

if (typeof module !== "undefined" && module.exports) {
    module.exports = SUM X;
    module.exports.SUM X = SUM X;
    module.exports.SumXAuth = SumXAuth;
}
