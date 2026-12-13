/* FlyRank Widget v2. Publish changes under a new versioned URL after release. */
(() => {
  "use strict";
  const script = document.currentScript;
  if (!script) return;
  const source = new URL(script.src);
  const id = source.searchParams.get("id");
  if (!id || !/^[0-9a-f-]{36}$/i.test(id)) return;
  const endpoint = source.origin + "/public/widgets/" + encodeURIComponent(id);

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  async function mount() {
    const host = element("div");
    host.setAttribute("data-flyrank-widget", id);
    host.lang = "en-GB";
    const root = host.attachShadow({ mode: "open" });
    if (script.parentElement && script.parentElement !== document.head) script.after(host);
    else document.body.append(host);
    const status = element("p", "Loading form…", "status");
    status.setAttribute("role", "status");
    status.setAttribute("aria-live", "polite");
    root.append(status);
    try {
      const response = await fetch(endpoint + "/config", { credentials: "omit" });
      if (!response.ok) throw new Error("This form is unavailable.");
      const config = await response.json();
      render(root, config, status);
    } catch (error) {
      status.textContent = "We could not load the form. Refresh the page to try again.";
    }
  }

  function render(root, config, status) {
    const style = element("style");
    style.textContent = [
      ":host{display:block;font:16px/1.5 Arial,sans-serif;color:#263746;color-scheme:light}",
      "*{box-sizing:border-box} [hidden]{display:none!important}",
      ".panel{--bg:#fff;--fg:#263746;--line:#b8cbd6;--accent:#17676b;background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:10px;padding:30px;max-width:460px;text-align:left}",
      ".dark{--bg:#12334a;--fg:#fff;--line:#7793a4;--accent:#a3e5df;color-scheme:dark}",
      "h2{font:500 27px/1.2 Georgia,serif;margin:0 0 12px}p{margin:0 0 20px}",
      "label{display:block;font-weight:600;margin:16px 0 6px}",
      "input,textarea{display:block;width:100%;font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--line);border-radius:5px;padding:10px 12px}",
      "textarea{min-height:100px;resize:vertical}button{font:600 15px Arial,sans-serif;cursor:pointer;border:0;border-radius:5px;padding:13px 18px;background:#17676b;color:white}",
      "button:disabled{opacity:.6;cursor:wait}.submit{width:100%;margin-top:22px}",
      "button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #478fe3;outline-offset:3px}",
      ".status{font-size:14px;margin:16px 0 0}.trap{position:absolute;left:-10000px;top:auto;width:1px;height:1px;overflow:hidden}",
      ".floating{position:fixed;right:20px;bottom:20px;z-index:2147483000;max-width:calc(100vw - 40px)}",
      ".floating .panel{margin-bottom:12px;max-height:75vh;overflow:auto}.close{float:right;padding:6px 10px;margin:0 0 8px 8px}",
      "@media(max-width:480px){.panel{padding:22px}.floating{right:12px;bottom:12px;max-width:calc(100vw - 24px)}}"
    ].join("\n");
    const panel = element("section", undefined, "panel");
    if (config.display_options.theme === "dark") panel.classList.add("dark");
    panel.append(element("h2", config.title));
    if (config.description) panel.append(element("p", config.description));
    const form = element("form");
    form.noValidate = true;
    const inputs = [];
    for (const definition of config.fields) {
      const label = element("label", definition.label);
      const input = element(definition.type === "textarea" ? "textarea" : "input");
      if (input.tagName === "INPUT") input.type = definition.type === "email" ? "email" : "text";
      input.name = definition.name;
      input.required = definition.required;
      input.maxLength = definition.max_length;
      // Labels wrap inputs, keeping each widget independent without global IDs.
      label.append(input);
      form.append(label);
      inputs.push(input);
      input.addEventListener("input", () => input.removeAttribute("aria-invalid"));
    }
    const trap = element("label", "Leave this field empty", "trap");
    trap.setAttribute("aria-hidden", "true");
    const honeypot = element("input");
    honeypot.name = "honeypot";
    honeypot.tabIndex = -1;
    honeypot.autocomplete = "off";
    trap.append(honeypot);
    const button = element("button", config.button_text, "submit");
    button.type = "submit";
    form.append(trap, button, status);
    panel.append(form);
    root.replaceChildren(style);
    if (config.display_options.placement === "popover") {
      const floating = element("div", undefined, "floating");
      const toggle = element("button", config.title);
      toggle.type = "button";
      toggle.setAttribute("aria-expanded", "false");
      const close = element("button", "Close", "close");
      close.type = "button";
      panel.prepend(close);
      panel.hidden = true;
      function open(value) {
        panel.hidden = !value;
        toggle.setAttribute("aria-expanded", String(value));
        if (value) inputs[0]?.focus();
        else toggle.focus();
      }
      toggle.addEventListener("click", () => open(panel.hidden));
      close.addEventListener("click", () => open(false));
      panel.addEventListener("keydown", (event) => { if (event.key === "Escape") open(false); });
      floating.append(panel, toggle);
      root.append(floating);
    } else root.append(panel);
    status.textContent = "";
    let previousBody = null;
    let requestKey = null;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (button.disabled) return;
      const invalid = inputs.find((input) => !input.validity.valid);
      if (invalid) {
        status.textContent = invalid.validity.valueMissing
          ? "Please complete this field."
          : invalid.validity.typeMismatch
            ? "Please enter a valid email address."
            : "Please check this field.";
        invalid.setAttribute("aria-invalid", "true");
        invalid.focus();
        return;
      }
      const data = Object.create(null);
      inputs.forEach((input) => { data[input.name] = input.value.trim(); });
      const body = JSON.stringify({ data, honeypot: honeypot.value });
      if (body !== previousBody || !requestKey) {
        requestKey = typeof crypto.randomUUID === "function" ? crypto.randomUUID()
          : Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
        previousBody = body;
      }
      button.disabled = true;
      status.textContent = "Sending…";
      try {
        const response = await fetch(endpoint + "/submissions", {
          method: "POST", credentials: "omit",
          headers: { "Content-Type": "application/json", "Idempotency-Key": requestKey }, body
        });
        if (!response.ok) {
          const result = await response.json().catch(() => ({}));
          if (response.status === 429) {
            throw new Error("Please wait " + (response.headers.get("Retry-After") || "a few") + " seconds before trying again.");
          }
          throw new Error(result.error?.message || "Check your details and try again.");
        }
        form.reset();
        requestKey = null;
        previousBody = null;
        status.textContent = "Thank you. We have received your enquiry.";
      } catch (error) {
        status.textContent = error instanceof TypeError
          ? "We could not confirm your submission. Try again; your enquiry will only be saved once."
          : error.message;
      } finally { button.disabled = false; }
    });
  }

  if (document.readyState === "loading" && script.parentElement === document.head) {
    document.addEventListener("DOMContentLoaded", mount, { once: true });
  } else mount();
})();
