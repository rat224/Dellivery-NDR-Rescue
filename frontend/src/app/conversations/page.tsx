
"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import {
  MessageSquare,
  Plus,
  Send,
  User,
  Bot,
  Loader2,
} from "lucide-react";

type ChatMessage = {
  id: number;
  sender: "customer" | "assistant";
  text: string;
};

type ConversationResponse = {
  status?: string;
  reply?: string;
  detail?: string;
};

export default function ConversationsPage() {
  const [awb, setAwb] = useState("");
  const [conversationId, setConversationId] = useState("");
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");

  async function startConversation() {
    if (!awb.trim()) {
      setError("Please enter a shipment AWB.");
      return;
    }

    setLoading(true);
    setError("");
    setMessages([]);
    setStatus("");

    const newId = `conv-${crypto.randomUUID()}`;

    try {
      const response = await api.post("/api/conversations", {
        conversation_id: newId,
        awb: awb.trim(),
      });

      setConversationId(response.data.conversation_id);
      setStatus("Conversation started successfully.");
    } catch (err: any) {
      setError(
        err.response?.data?.detail || "Unable to start conversation."
      );
    } finally {
      setLoading(false);
    }
  }

  async function sendMessage() {
    if (!message.trim() || !conversationId || loading) return;

    const customerMessage = message.trim();

    setMessages((previous) => [
      ...previous,
      {
        id: Date.now(),
        sender: "customer",
        text: customerMessage,
      },
    ]);

    setMessage("");
    setLoading(true);
    setError("");

    try {
      const response = await api.post<ConversationResponse>(
        `/api/conversations/${encodeURIComponent(conversationId)}/messages`,
        {
          message: customerMessage,
        }
      );

      const data = response.data;

      if (data.reply) {
        setMessages((previous) => [
          ...previous,
          {
            id: Date.now() + 1,
            sender: "assistant",
            text: data.reply!,
          },
        ]);
      }

      setStatus(`Conversation status: ${data.status || "processed"}`);
    } catch (err: any) {
      setError(
        err.response?.data?.detail || "Unable to send message."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="text-sm font-medium text-blue-600">
          CUSTOMER SUPPORT
        </p>
        <h1 className="mt-1 text-3xl font-bold">Conversations</h1>
        <p className="mt-2 text-sm text-slate-500">
          Manage customer conversations and shipment recovery.
        </p>
      </div>

      <div className="rounded-2xl border bg-white p-6">
        <div className="flex items-center justify-between">
          <h2 className="font-bold">Conversation Management</h2>
          <MessageSquare className="text-blue-600" />
        </div>

        <div className="mt-5 flex flex-col gap-3 sm:flex-row">
          <input
            value={awb}
            onChange={(e) => setAwb(e.target.value)}
            placeholder="Enter shipment AWB"
            disabled={!!conversationId || loading}
            className="w-full rounded-lg border p-3 text-sm outline-none focus:border-blue-500"
          />

          {!conversationId ? (
            <button
              onClick={startConversation}
              disabled={loading}
              className="flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-sm text-white disabled:opacity-50"
            >
              {loading ? (
                <Loader2 size={17} className="animate-spin" />
              ) : (
                <Plus size={17} />
              )}
              New Conversation
            </button>
          ) : (
            <button
              onClick={() => {
                setConversationId("");
                setMessages([]);
                setStatus("");
                setError("");
              }}
              className="rounded-lg border px-5 py-3 text-sm"
            >
              New
            </button>
          )}
        </div>

        {conversationId && (
          <p className="mt-3 break-all text-xs text-slate-500">
            Conversation ID: {conversationId}
          </p>
        )}

        {status && (
          <p className="mt-3 text-sm text-green-700">{status}</p>
        )}

        {error && (
          <p className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">
            {error}
          </p>
        )}
      </div>

      {conversationId && (
        <div className="overflow-hidden rounded-2xl border bg-white">
          <div className="border-b p-5">
            <h2 className="font-bold">Customer Chat</h2>
            <p className="mt-1 text-xs text-slate-500">
              AWB: {awb}
            </p>
          </div>

          <div className="min-h-64 space-y-4 bg-slate-50 p-5">
            {messages.length === 0 && (
              <p className="py-12 text-center text-sm text-slate-400">
                No messages yet. Send a test message to begin.
              </p>
            )}

            {messages.map((item) => (
              <div
                key={item.id}
                className={`flex gap-3 ${
                  item.sender === "customer"
                    ? "justify-end"
                    : "justify-start"
                }`}
              >
                {item.sender === "assistant" && (
                  <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-100 text-blue-700">
                    <Bot size={18} />
                  </div>
                )}

                <div
                  className={`max-w-[80%] rounded-xl p-3 text-sm ${
                    item.sender === "customer"
                      ? "bg-blue-600 text-white"
                      : "border bg-white text-slate-800"
                  }`}
                >
                  {item.text}
                </div>

                {item.sender === "customer" && (
                  <div className="flex h-9 w-9 items-center justify-center rounded-full bg-slate-200 text-slate-700">
                    <User size={18} />
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="flex items-center gap-2 text-sm text-slate-500">
                <Loader2 size={16} className="animate-spin" />
                Processing message...
              </div>
            )}
          </div>

          <div className="flex gap-3 border-t p-4">
            <input
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") sendMessage();
              }}
              placeholder="Type a customer message..."
              className="min-w-0 flex-1 rounded-lg border p-3 text-sm outline-none focus:border-blue-500"
              disabled={loading}
            />

            <button
              onClick={sendMessage}
              disabled={loading || !message.trim()}
              className="flex items-center gap-2 rounded-lg bg-blue-600 px-5 text-white disabled:opacity-50"
            >
              <Send size={17} />
              Send
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
