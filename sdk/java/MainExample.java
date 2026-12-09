package sdk.java;

import java.util.Scanner;

public class MainExample {
    public static void main(String[] args) {
        System.out.println("==================================================");
        System.out.println("⚡ SUM X Xiter Auth Java Client Demo ⚡");
        System.out.println("==================================================");

        // 1. Enter your Application Credentials from Admin Dashboard
        String appName = "PANEL";
        String appId = "32CUFGiBFU";
        String secret = "ead2a264cee204f83d8e0443bc1935c5a817cb22048ac9dd45c6570f4d7069c0";
        String version = "1.0";
        String apiUrl = "http://127.0.0.1:5000/api/v1";

        SumXAuth auth = new SumXAuth(appName, appId, secret, version, apiUrl);

        System.out.println("[*] Connecting to SUM X Xiter Auth Server...");
        if (!auth.init()) {
            System.err.println("[-] Handshake Failed! Ensure server is running.");
            return;
        }

        System.out.println("[+] Connected successfully!");
        System.out.println("[*] HWID: " + auth.hwid);

        Scanner scanner = new Scanner(System.in);
        System.out.println("\nSelect Authentication Method:");
        System.out.println("1. Login (Username & Password)");
        System.out.println("2. Register (Username, Password & Key)");
        System.out.println("3. License Key Only");
        System.out.print("Choice (1-3): ");
        String choice = scanner.nextLine().trim();

        boolean authSuccess = false;

        if ("1".equals(choice)) {
            System.out.print("Enter Username: ");
            String u = scanner.nextLine().trim();
            System.out.print("Enter Password: ");
            String p = scanner.nextLine().trim();
            authSuccess = auth.login(u, p);
        } else if ("2".equals(choice)) {
            System.out.print("Choose Username: ");
            String u = scanner.nextLine().trim();
            System.out.print("Choose Password: ");
            String p = scanner.nextLine().trim();
            System.out.print("Enter License Key: ");
            String k = scanner.nextLine().trim();
            authSuccess = auth.register(u, p, k);
        } else {
            System.out.print("Enter License Key: ");
            String k = scanner.nextLine().trim();
            authSuccess = auth.license(k);
        }

        if (authSuccess) {
            System.out.println("\n[+] ==========================================");
            System.out.println("[+] Login Successful!");
            System.out.println("[+] Username: " + auth.user.username);
            System.out.println("[+] Subscription Expiry: " + auth.user.expiry);
            System.out.println("[+] Access Level: " + auth.user.level);
            System.out.println("[+] ==========================================\n");

            // Accessing server protected variable
            String secretVar = auth.getVar("welcome_message");
            if (!secretVar.isEmpty()) {
                System.out.println("[*] Remote Protected Variable: " + secretVar);
            }

            System.out.println("[*] Starting main protected application code...");
        } else {
            System.err.println("[-] Authentication Failed! Exiting.");
        }
        scanner.close();
    }
}
