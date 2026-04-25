"use client";

import { Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import React, { useState } from "react";
import { useRouter } from "next/navigation";

export default function Home() {
  // Login States
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [loginError, setLoginError] = useState("");

  // Andere States
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadSuccessful, setUploadSuccessful] = useState(false);
  const router = useRouter();



    // Neue States für Registrierung
  const [isRegister, setIsRegister] = useState(false);
  const [regUsername, setRegUsername] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regError, setRegError] = useState("");

  // Registrierungshandler
  const handleRegister = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setRegError("");
    try {
      const res = await fetch("http://localhost:8000/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: regUsername,
          email: regEmail,
          password: regPassword,
        }),
      });
      if (!res.ok) {
        throw new Error("Registration failed");
      }
      // Nach erfolgreicher Registrierung in den Login-Modus wechseln
      setIsRegister(false);
    } catch (error) {
      setRegError("Registration failed. Please try again.");
      console.error("Registration error:", error);
    }
  };

  // Login-Handler
    const handleLogin = async (e: React.FormEvent<HTMLFormElement>) => {
      e.preventDefault();
      setLoginError("");
      try {
        // We send the login credentials as URL-encoded form data.
        const formData = new URLSearchParams();
        formData.append("username", username);
        formData.append("password", password);
        const res = await fetch("http://localhost:8000/login", {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: formData.toString(),
        });
        if (!res.ok) {
          throw new Error("Invalid credentials");
        }
        const data = await res.json();
        setToken(data.access_token);
        localStorage.setItem("access_token", data.access_token);
        // Store the username for later use.
        localStorage.setItem("username", username);
      } catch (error) {
        setLoginError("Login failed. Please check your credentials.");
        console.error("Login error:", error);
      }
    };
  

  // File Upload-Handler
  const handleFileChange = async (event: React.ChangeEvent<HTMLInputElement>) => {
    if (event.target.files && event.target.files.length > 0) {
      setUploadedFile(event.target.files[0]);
      await fileUpload(event.target.files[0]);
    }
  };

  const fileUpload = async (file: File) => {
    setUploading(true);
    try {
      const formData = new FormData();
      // Add the missing user_id field (for example, using the username)
      formData.append("user_id", username);
      formData.append("pdf_file", file);
      const res = await fetch("http://localhost:8000/upload-pdf", {
        method: "POST",
        body: formData,
        // Optional: If needed, include an Authorization header:
        // headers: { "Authorization": `Bearer ${token}` }
      });
      const data = await res.json();
      if (data.response === "PDF erfolgreich hochgeladen und verarbeitet.") {
        setUploadSuccessful(true);
      }
    } catch (error) {
      console.error("Error uploading file:", error);
    } finally {
      setUploading(false);
    }
  };
  

  const handleAnalysis = () => {
    if (uploadSuccessful) {
      router.push("/chat");
    }
  };

  const handleKeyPress = (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      // Hier wird der Chat-Handler aufgerufen, falls benötigt.
    }
  };

  // Wenn kein Token vorhanden ist, wird der Login-Bereich angezeigt
  if (!token) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen">
        {!isRegister ? (
          <>
            <h1 className="text-4xl font-bold mb-4">Login</h1>
            <form onSubmit={handleLogin} className="flex flex-col gap-4 w-80">
              <input
                type="text"
                placeholder="Username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="p-2 border rounded"
              />
              <input
                type="password"
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="p-2 border rounded"
              />
              {loginError && <p className="text-red-500">{loginError}</p>}
              <Button type="submit">Login</Button>
            </form>
            <p className="mt-4">
              Don't have an account?{" "}
              <button onClick={() => setIsRegister(true)} className="text-blue-500 underline">
                Register here
              </button>
            </p>
          </>
        ) : (
          <>
            <h1 className="text-4xl font-bold mb-4">Register</h1>
            <form onSubmit={handleRegister} className="flex flex-col gap-4 w-80">
              <input
                type="text"
                placeholder="Username"
                value={regUsername}
                onChange={(e) => setRegUsername(e.target.value)}
                className="p-2 border rounded"
              />
              <input
                type="email"
                placeholder="Email"
                value={regEmail}
                onChange={(e) => setRegEmail(e.target.value)}
                className="p-2 border rounded"
              />
              <input
                type="password"
                placeholder="Password"
                value={regPassword}
                onChange={(e) => setRegPassword(e.target.value)}
                className="p-2 border rounded"
              />
              {regError && <p className="text-red-500">{regError}</p>}
              <Button type="submit">Register</Button>
            </form>
            <p className="mt-4">
              Already have an account?{" "}
              <button onClick={() => setIsRegister(false)} className="text-blue-500 underline">
                Login here
              </button>
            </p>
          </>
        )}
      </div>
    );
  }
  

  // Wenn der Benutzer eingeloggt ist, wird die Hauptanwendung angezeigt
  return (
    <div className="grid grid-rows-[20px_1fr_20px] items-center justify-items-center min-h-screen p-8 pb-20 gap-16 sm:p-20 font-[family-name:var(--font-geist-sans)]">
      <main className="row-start-2 flex flex-col gap-8 items-center">
        <div className="max-w-4xl mx-auto text-center">
          <h1 className="text-6xl font-bold">
            Das weltweit einzige KI-Tool optimiert für die Analyse von Gesellschaftsverträgen.
          </h1>
          <br />
          <p className="text-xl">
            Lass Gesellschaftsverträge von unserer KI analysieren, stelle Fragen und erhalte dedizierte Antworten zum hochgeladenen Dokument.
          </p>
        </div>

        <div className="border-dashed border-2 border-gray-400 p-4 rounded-lg text-center w-[400px] h-[100px] flex items-center justify-center">
          <input
            type="file"
            accept=".pdf,.doc,.docx"
            onChange={handleFileChange}
            className="hidden"
            id="fileUpload"
          />
          <label htmlFor="fileUpload" className="cursor-pointer">
            {uploadedFile ? `Uploaded: ${uploadedFile.name}` : "Ziehe eine Datei hierhin oder klicke um hochzuladen"}
          </label>
        </div>

        <Button onClick={handleAnalysis} disabled={!uploadSuccessful || uploading}>
          {uploading ? (
            <>
              <Loader2 className="animate-spin mr-2" /> Bitte warten
            </>
          ) : (
            "Jetzt analysieren"
          )}
        </Button>
      </main>
    </div>
  );
}
