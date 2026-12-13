"use strict";
const parameters = new URLSearchParams(location.search);
const widget = parameters.get("widget");
const setup = document.getElementById("setup");
if (widget && /^[0-9a-f-]{36}$/i.test(widget)) {
  const script = document.createElement("script");
  const api = new URL(parameters.get("api") || "http://localhost:8000");
  if (!["http:", "https:"].includes(api.protocol)) throw new Error("Invalid origin");
  script.src = api.origin + "/assets/widget.v2.js?id=" + encodeURIComponent(widget);
  script.async = true;
  document.getElementById("widget-slot").append(script);
} else setup.hidden = false;
document.getElementById("setup-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const input = document.getElementById("widget-id");
  const value = input.value.trim();
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(value)) {
    document.getElementById("setup-status").textContent = "Enter a valid widget UUID.";
    input.setAttribute("aria-invalid", "true");
    input.focus();
    return;
  }
  parameters.set("widget", value);
  location.search = parameters.toString();
});
