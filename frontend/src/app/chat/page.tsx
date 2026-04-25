"use client";

import React, { useState, useRef, useEffect } from "react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import {jwtDecode} from "jwt-decode";


export default function ChatPage() {
  const [messages, setMessages] = useState<
    { text: string; sender: "user" | "bot" }[]
  >([]);
  const [inputValue, setInputValue] = useState("");
  const [companyName, setCompanyName] = useState(""); // Zustand für den Firmennamen
  const [notaryName, setNotaryName] = useState("");   // Zustand für den Notarnamen
  const [legalSeat, setLegalSeat] = useState("");     // Zustand für den Rechts- und Verwaltungssitz
  const [representation, setRepresentation] = useState("");
  const [businessPurpose, setBusinessPurpose] = useState(""); // Zustand für Zweck und Gegenstand
  const [legalForm, setLegalForm] = useState("");
  const [capital, setCapital] = useState("");
  const [shareDistribution, setShareDistribution] = useState("");
  const [annualReport, setAnnualReport] = useState("");

  // Example: retrieve the username from local storage (make sure it is set during login)
  const userId = localStorage.getItem("username") || "defaultUserId";


  const getUserIdFromToken = () => {
    const token = localStorage.getItem("access_token");
    if (token) {
      try {
        const decoded: any = jwtDecode(token);
        return decoded.sub; // 'sub' is the username as per your login implementation.
      } catch (error) {
        console.error("Error decoding token:", error);
      }
    }
    return null;
  };

  // Referenz für den Scroll-Bereich
  const scrollAreaRef = useRef<HTMLDivElement | null>(null);

  // Startup-Event: Beim Laden des Components werden Zusammenfassung, Firmenname, Notarnamen und Rechts- und Verwaltungssitz abgefragt
  useEffect(() => {
    async function startup() {
      const userId = localStorage.getItem("username") || "defaultUserId";
      // Firmenname abfragen
      try {
        const resCompany = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_input:
              "Was ist der offizielle Namen der Gesellschaft ? Oft steht der Name mit 'Name' GmbH. Gib als Antwort nur den reinen Firmennamen zurück, ohne zusätzliche Erläuterungen oder Formatierungen. Die Antwort soll maximal 3 Wörter lang sein.WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Achte bitte auf korrekte Rechtschreibung.",
          }),
        });
        const dataCompany = await resCompany.json();
        setCompanyName(dataCompany.response);
      } catch (error) {
        console.error("Error fetching company name:", error);
      }

      // Rechts- und Verwaltungssitz abfragen
      try {
        const resLegalSeat = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_input:
              "Wo ist der Sitz der Gesellschaft? Gib als Antwort nur den reinen Standort zurück, ohne zusätzliche Erklärungen.WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Achte bitte auf korrekte Rechtschreibung.",
          }),
        });
        const dataLegalSeat = await resLegalSeat.json();
        setLegalSeat(dataLegalSeat.response);
      } catch (error) {
        console.error("Error fetching legal seat:", error);
      }
      // Zweck und Gegenstand des Unternehmens abfragen
      try {
        const resPurpose = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_input:
              "Was ist der Zweck und Gegenstand des Unternehmens? Gib als Antwort nur den reinen Text zurück, ohne zusätzliche Erklärungen. Beschränke deine Antwort auf 60 Wörter oder weniger.WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Achte bitte auf korrekte Rechtschreibung.",
          }),
        });
        const dataPurpose = await resPurpose.json();
        setBusinessPurpose(dataPurpose.response);
      } catch (error) {
        console.error("Error fetching business purpose:", error);
      }
      // Stammkapital abfragen
      try {
        const resCapital = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_input:
              "Wie hoch ist das Stammkapital der Gesellschaft? Gib als Antwort nur den Betrag zurück, ohne zusätzliche Erklärungen. WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Achte bitte auf korrekte Rechtschreibung.",
          }),
        });
        const dataCapital = await resCapital.json();
        setCapital(dataCapital.response);
      } catch (error) {
        console.error("Error fetching capital:", error);
      }

      // Vertretungsdetails abrufen
      try {
        const resRepresentation = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_input:
              "Erkläre, wie die Vertretung der Gesellschaft im Vertrag geregelt ist. Beschreibe die Modalitäten der Geschäftsführung sowie die Unterschiede zwischen Einzelvertretung und Mehrvertretung. Beschränke deine Antwort auf 40 Wörter oder weniger. Du kommunizierst ausschließlich auf Deutsch! Achte bitte auf korrekte Rechtschreibung.",
          }),
        });
        const dataRepresentation = await resRepresentation.json();
        setRepresentation(dataRepresentation.response);
      } catch (error) {
        console.error("Error fetching representation details:", error);
      }

      // 2. Im useEffect den Abruf der Details zum Jahresabschluss und Gewinnverwendung ergänzen:
      try {
        const resAnnualReport = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_input:
              "Erkläre den Prozess der Aufstellung des Jahresabschlusses und die Gewinnverwendung im Gesellschaftsvertrag. Gehe darauf ein, wie der Jahresabschluss erstellt, den Gesellschaftern vorgelegt und die Gewinne im Verhältnis der Geschäftsanteile verteilt werden. Beschränke deine Antwort auf 40 Wörter oder weniger. Du kommunizierst ausschließlich auf Deutsch! Achte bitte auf korrekte Rechtschreibung.",
          }),
        });
        const dataAnnualReport = await resAnnualReport.json();
        setAnnualReport(dataAnnualReport.response);
      } catch (error) {
        console.error("Error fetching annual report and profit distribution details:", error);
      }


      // Rechtsform abfragen
      try {
        const resLegalForm = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_input:
              "Welche Rechtsform hat die Gesellschaft (z. B. GmbH, AG, OHG)? Wichtig ! Gib als Antwort nur die Rechtsform zurück, ohne zusätzliche Erklärungen. Zum beispiel bei einer GmbH gebe nur GmbH wieder.WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Achte bitte auf korrekte Rechtschreibung.",
          }),
        });
        const dataLegalForm = await resLegalForm.json();
        setLegalForm(dataLegalForm.response);
      } catch (error) {
        console.error("Error fetching legal form:", error);
      }

    
      // Notarnamen abfragen
      try {
        const resNotary = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_input:
              "Was ist der Name des Notars der dieses Dokument beglaubigt hat? Oft steht dieser am ende in dem Dokument mit 'Name', Notar. Gib als Antwort nur den Notarnamen an, ohne weitere Erklärungen.WICHTIG: Du kommunizierst ausschließlich auf Deutsch! Achte bitte auf korrekte Rechtschreibung.",
          }),
        });
        const dataNotary = await resNotary.json();
        setNotaryName(dataNotary.response);
      } catch (error) {
        console.error("Error fetching notary name:", error);
      }

      
    }
    startup();
  }, []); // Wird nur einmal beim ersten Rendern ausgeführt

  const handleSendMessage = async () => {
    if (inputValue.trim()) {
      const newMessage = { user_input: inputValue };
  
      // Add user's message to the chat.
      setMessages((prev) => [...prev, { text: inputValue, sender: "user" }]);
  
      try {
        // Retrieve the user_id using the helper function.
        const userId = getUserIdFromToken() || "defaultUserId";
        // Include user_id as a query parameter in the fetch URL.
        const res = await fetch(`http://localhost:8000/api/chat?user_id=${userId}`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(newMessage),
        });
        const data = await res.json();
  
        // Add the bot's response to the chat.
        setMessages((prev) => [...prev, { text: data.response, sender: "bot" }]);
      } catch (error) {
        console.error("Error sending message:", error);
      }
      setInputValue(""); // Clear the input field.
    }
  };
  
  

  const handleKeyPress = (event: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSendMessage();
    }
  };

  // Automatisch nach unten scrollen, wenn neue Nachrichten hinzukommen
  useEffect(() => {
    if (scrollAreaRef.current) {
      scrollAreaRef.current.scrollTop = scrollAreaRef.current.scrollHeight;
    }
  }, [messages]);

  return (
    <div>
      <header className="text-2xl font-bold text-black">
        <h1>Chat</h1>
      </header>
      <main className="min-h-[800px] flex gap-[100px] mt-8">
          <div className="flex-1 max-w-[500px] ml-[100px]">
          {/* Neue Top-Box im modernen Look */}
          <div className="bg-white shadow rounded-md mb-4 divide-x divide-gray-300 flex">
            <div className="flex-1 text-center p-4">
              <Badge className="mb-2">Firma</Badge>
              <p className="text-lg font-semibold">{companyName || "Lade Firmennamen..."}</p>
            </div>
            <div className="flex-1 text-center p-4">
              <Badge className="mb-2">Rechtsform</Badge>
              <p className="text-lg font-semibold">{legalForm || "Lade Rechtsform..."}</p>
            </div>
            <div className="flex-1 text-center p-4">
              <Badge className="mb-2">Notar</Badge>
              <p className="text-lg font-semibold">{notaryName || "Lade Notarnamen..."}</p>
            </div>
          </div>
          {/* Restliche Informationen in ScrollArea */}
          <ScrollArea className="h-full w-full rounded-md border p-4">
            {/* Rechts- und Verwaltungssitz */}
            <div className="bg-gray-100 p-4 rounded-md mb-4">
              <Badge className="mt-2">Rechts- und Verwaltungssitz</Badge>
              <p>{legalSeat || "Lade Rechts- und Verwaltungssitz..."}</p>
            </div>
            {/* Zweck und Gegenstand */}
            <div className="bg-gray-100 p-4 rounded-md mb-4">
              <Badge className="mt-2">Zweck und Gegenstand</Badge>
              <p>{businessPurpose || "Lade Zweck und Gegenstand..."}</p>
            </div>
            {/* Stammkapital */}
            <div className="bg-gray-100 p-4 rounded-md mb-4">
              <Badge className="mt-2">Stammkapital</Badge>
              <p>{capital || "Lade Stammkapital..."}</p>
            </div>
            {/* Vertretung */}
            <div className="bg-gray-100 p-4 rounded-md mb-4">
              <Badge className="mt-2">Vertretung</Badge>
              <p>{representation || "Lade Vertretungsdetails..."}</p>
            </div>
            {/* Jahresabschluss & Gewinnverwendung */}
            <div className="bg-gray-100 p-4 rounded-md mb-4">
              <Badge className="mt-2">Jahresabschluss & Gewinnverwendung</Badge>
              <p>{annualReport || "Lade Details zum Jahresabschluss und Gewinnverwendung..."}</p>
            </div>
          </ScrollArea>
        </div>



        <div className="flex-1 w-full mr-[100px] flex flex-col">
          {/* Neues Informationsfeld über dem Chatbereich */}
          <div className="mb-4 p-4 bg-black text-white text-xl text-center rounded-md">
            <p>Möchten Sie dem KI-Assistenten eine Frage über den Gesellschaftsvertrag stellen? </p>
          </div>


          <div
            ref={scrollAreaRef}
            className="flex-1 overflow-auto p-4 border max-h-[600px]"
          >
            {messages.map((message, index) => (
              <div
                key={index}
                className={`mb-4 ${
                  message.sender === "user" ? "text-right" : "text-left"
                }`}
              >
                <div
                  className={`inline-block px-4 py-2 rounded-lg ${
                    message.sender === "user"
                      ? "bg-blue-500 text-white"
                      : "bg-gray-300 text-black"
                  }`}
                >
                  {message.text}
                </div>
              </div>
            ))}
          </div>
          <Textarea
            className="w-full"
            placeholder="Type your message here."
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={handleKeyPress}
          />
        </div>

      </main>
    </div>
  );
}
