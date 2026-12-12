"use client";

import { useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";

type Msg = { role: "user" | "assistant"; content: string };

export default function Home() {
  const [token, setToken] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function auth(path: "register" | "login") {
    setError("");
    const res = await fetch(`${API_BASE}/auth/${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    if (!res.ok) {
      setError(`${path} failed (${res.status})`);
      return;
    }
    const data = (await res.json()) as { token: string };
    setToken(data.token);
  }

  async function send(event: React.FormEvent) {
    event.preventDefault();
    const text = input.trim();
    if (!text || !token || busy) return;
    setInput("");
    setBusy(true);
    setError("");
    setMessages((m) => [...m, { role: "user", content: text }, { role: "assistant", content: "" }]);

    try {
      const res = await fetch(`${API_BASE}/v1/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ message: text, conversation_id: conversationId }),
      });
      if (!res.ok || !res.body) {
        setError(`chat failed (${res.status})`);
        return;
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";
        for (const evt of events) {
          const dataLine = evt.split("\n").find((l) => l.startsWith("data: "));
          if (!dataLine) continue;
          let obj: { token?: string; conversation_id?: number };
          try {
            obj = JSON.parse(dataLine.slice("data: ".length));
          } catch {
            continue;
          }
          if (obj.conversation_id !== undefined) setConversationId(obj.conversation_id);
          if (obj.token !== undefined) {
            const tok = obj.token;
            setMessages((m) => {
              const copy = m.slice();
              const last = copy[copy.length - 1];
              copy[copy.length - 1] = { role: "assistant", content: last.content + tok };
              return copy;
            });
          }
        }
      }
    } catch {
      setError("network error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main>
      <h1>fullstack-ai-chat</h1>
      <p className="sub">Streaming replies over SSE · API: {API_BASE}</p>

      {!token ? (
        <div className="auth">
          <input placeholder="username" value={username} onChange={(e) => setUsername(e.target.value)} />
          <input
            placeholder="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <button onClick={() => auth("register")}>Register</button>
          <button onClick={() => auth("login")}>Log in</button>
        </div>
      ) : (
        <p className="note">Signed in. Start chatting below.</p>
      )}

      {error && (
        <p className="note" role="alert">
          {error}
        </p>
      )}

      <div className="msgs">
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <div className="role">{m.role}</div>
            {m.content || (m.role === "assistant" && busy ? "…" : "")}
          </div>
        ))}
      </div>

      <div className="composer">
        <form onSubmit={send}>
          <input
            placeholder={token ? "Message…" : "Register or log in first"}
            value={input}
            disabled={!token || busy}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" disabled={!token || busy}>
            Send
          </button>
        </form>
      </div>
    </main>
  );
}
