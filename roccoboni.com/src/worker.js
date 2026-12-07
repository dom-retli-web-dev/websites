// roccoboni.com
// Serves the files in ./public, and handles the contact form at POST /api/contact by
// emailing the message to Rocco through Cloudflare Email Routing.
//
// The inbox address is the CONTACT_TO secret, not in this file, because the repo is public.
// One-time setup is in this folder's README.md.

import { EmailMessage } from "cloudflare:email";

const SITE = "roccoboni.com";
const FROM = `website@${SITE}`; // any address on the domain; Email Routing must be on for it

const MAX = { name: 120, email: 254, message: 5000 };
// No spaces, angle brackets, quotes or line breaks, so it is safe in a header.
const EMAIL = /^[^\s@<>()[\]\\,;:"]+@[^\s@<>()[\]\\,;:"]+\.[^\s@<>()[\]\\,;:"]{2,}$/;
const SEND_FAILED = "Sorry, your message could not be sent. Please try again in a moment.";

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/contact") {
      if (request.method !== "POST") {
        return new Response("Method Not Allowed", { status: 405, headers: { Allow: "POST" } });
      }
      return contact(request, env);
    }
    return env.ASSETS.fetch(request);
  },
};

async function contact(request, env) {
  const wantsJson = (request.headers.get("Accept") || "").includes("application/json");
  const reply = (status, error) => {
    if (wantsJson) return Response.json(error ? { ok: false, error } : { ok: true }, { status });
    if (!error) return Response.redirect(new URL("/thank-you", request.url).toString(), 303);
    return new Response(`${error}\n\nPlease go back and try again.`, {
      status,
      headers: { "Content-Type": "text/plain; charset=utf-8" },
    });
  };

  let form;
  try {
    form = await request.formData();
  } catch {
    return reply(400, "Your message could not be read.");
  }
  const field = (key) => String(form.get(key) ?? "").trim();
  const name = field("name").replace(/[\x00-\x1f\x7f]+/g, " ");
  const email = field("email");
  const message = field("message").replace(/\r\n?/g, "\n");

  // People never see the "company" field; bots fill it in. Pretend it worked.
  if (field("company")) return reply(200);

  if (!name || !email || !message) return reply(400, "Please fill in your name, email and message.");
  if (name.length > MAX.name || message.length > MAX.message) return reply(400, "Your message is too long.");
  if (email.length > MAX.email || !EMAIL.test(email)) return reply(400, "Please check your email address.");

  const to = env.CONTACT_TO;
  if (!to) {
    console.error("contact form: the CONTACT_TO secret is not set");
    return reply(500, SEND_FAILED);
  }

  try {
    await env.SEND_EMAIL.send(new EmailMessage(FROM, to, buildEmail({ to, name, email, message })));
  } catch (err) {
    console.error("contact form: sending failed:", err && err.message);
    return reply(502, SEND_FAILED);
  }
  return reply(200);
}

// A plain-text email. Reply-To is the visitor, so Rocco can answer with Reply.
function buildEmail({ to, name, email, message, date = new Date(), id = crypto.randomUUID() }) {
  const body = [
    `New message from the contact form on ${SITE}.`,
    "",
    `Name:  ${name}`,
    `Email: ${email}`,
    "",
    message,
    "",
    "--",
    `Reply to this email to answer ${name} directly.`,
  ].join("\n");

  const headers = [
    `From: "${SITE}" <${FROM}>`,
    `To: <${to}>`,
    `Reply-To: ${encodeWords(name)} <${email}>`,
    `Subject: ${encodeWords(`Message from ${SITE}: ${name}`)}`,
    `Date: ${date.toUTCString()}`,
    `Message-ID: <${id}@${SITE}>`,
    "MIME-Version: 1.0",
    "Content-Type: text/plain; charset=utf-8",
    "Content-Transfer-Encoding: base64",
  ];
  return `${headers.join("\r\n")}\r\n\r\n${wrap(base64(body.replace(/\n/g, "\r\n")))}\r\n`;
}

// RFC 2047 encoded words. 39 bytes each keeps every header line under 78 characters.
function encodeWords(text) {
  const words = [];
  let chunk = "";
  for (const ch of text) {
    if (utf8(chunk + ch).length > 39) {
      words.push(chunk);
      chunk = "";
    }
    chunk += ch;
  }
  if (chunk) words.push(chunk);
  return words.map((w) => `=?UTF-8?B?${base64(w)}?=`).join("\r\n ");
}

function utf8(text) {
  return new TextEncoder().encode(text);
}

function base64(text) {
  let binary = "";
  for (const byte of utf8(text)) binary += String.fromCharCode(byte);
  return btoa(binary);
}

function wrap(text, width = 76) {
  const lines = [];
  for (let i = 0; i < text.length; i += width) lines.push(text.slice(i, i + width));
  return lines.join("\r\n");
}
