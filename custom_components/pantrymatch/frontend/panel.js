const el = (tag, text) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  return n;
};
const key = (x) => x.trim().toLowerCase().replace(/\s+/g, " ");
const greetings = ['What shall we cook?', 'What’s on the menu?', 'Hungry for ideas?', 'Let’s raid the pantry!', 'What takes your fancy?'];

class PantryMatch extends HTMLElement {
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
<style>
:host{display:block;height:100%;overflow:auto;background:var(--primary-background-color,#11191e);color:var(--primary-text-color,#f5fafc);font-family:var(--ha-font-family-body,Roboto,system-ui,sans-serif);font-size:16px;line-height:1.5;overflow-wrap:anywhere;--accent:var(--primary-color,#79dfcd)}
*{box-sizing:border-box}header,.row{display:flex;align-items:center;gap:12px;flex-wrap:wrap}header{padding:10px 16px;background:var(--app-header-background-color,#1c292f);color:var(--app-header-text-color,inherit)}h1,h2,p{margin:0}h1{font-size:1.25em;flex:1}svg{width:38px;height:38px}main{max-width:900px;margin:auto;padding:20px 16px 80px}h2{font-size:1.15em}ha-card{display:block;padding:20px;margin-top:14px;border-radius:var(--ha-card-border-radius,14px);background:var(--ha-card-background,var(--card-background-color,#1d292e));border:1px solid var(--divider-color,#394b50)}button,select,input{font:inherit;max-width:100%;min-height:44px;border-radius:10px;padding:7px 12px;background:var(--card-background-color,#233238);color:var(--primary-text-color,#fff);border:1px solid var(--secondary-text-color,#a0b6bd)}button,select,summary,label{cursor:pointer}button{font-weight:600}button:disabled{opacity:.55;cursor:default}button.add{background:#00685e;color:white;border:1px solid #78d6bd;margin-top:12px}label{display:flex;align-items:center;gap:10px;min-height:44px}input[type=checkbox]{width:22px;height:22px;min-height:0;flex-shrink:0;accent-color:var(--accent)}input[type=search]{flex:1;min-width:10em}.row{margin:16px 0}summary{padding:12px 0;font-weight:600}p{margin-top:8px}fieldset{border:0;padding:0;margin:0;min-width:0}legend{font-weight:600}*:focus-visible{outline:3px solid var(--accent);outline-offset:3px}.badge{display:inline-block;padding:3px 10px;border-radius:18px;border:1px solid currentColor;font-size:.9em;margin-bottom:8px}.ready{background:#b8f4d3;color:#103827}#notice{font-weight:600}#status{color:var(--secondary-text-color,#c1d1d6)}
ha-card a{display:block;color:inherit} ha-card img{width:100%;aspect-ratio:2/1;object-fit:cover;border-radius:14px} ha-card{border-top:4px solid #a23cff} form label,form input{display:block;margin-block:.6rem} :focus-visible{outline:3px solid currentColor;outline-offset:3px}.row[hidden]{display:none}.heading{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}</style><header><ha-menu-button></ha-menu-button><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128" aria-hidden="true"><rect width="128" height="128" rx="32" fill="#00665e"/><path fill="#aff3bc" d="M62 52Q26 52 28 20Q62 20 62 52M67 51Q65 12 104 15Q104 51 67 51"/><path fill="white" d="M15 59H113Q109 93 81 102V109H47V102Q19 93 15 59"/><path d="M47 77L59 88L81 67" fill="none" stroke="#00665e" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg><h1>PantryMatch</h1><button id="refresh">Refresh</button></header>
<main><div class="heading"><h2>${greetings[Math.floor(Math.random() * greetings.length)]}</h2><button type="button" id="filters" aria-controls="filter-fields" aria-expanded="false">Filters</button></div>
<div class="row" id="filter-fields" hidden><input type="search" placeholder="Find a recipe" aria-label="Find a recipe"><select aria-label="Missing ingredients" id="limit"><option value="all">All recipes</option><option value="0">Nothing missing</option><option value="1">Up to 1 missing</option><option value="3">Up to 3 missing</option></select></div>
<p id="notice" role="status"></p><p id="status" role="status"></p><section aria-label="Meal suggestions"></section></main>`;
    this.q = (s) => root.querySelector(s);
    this.status = this.q("#status");
    this.notice = this.q("#notice");
    const toggle = this.q("#filters");
    const fields = this.q("#filter-fields");
    toggle.onclick = () => {
      fields.hidden = !fields.hidden;
      toggle.setAttribute("aria-expanded", String(!fields.hidden));
    };
    fields.onkeydown = event => {
      if (event.key !== "Escape") return;
      event.preventDefault();
      event.stopPropagation();
      toggle.click();
      toggle.focus();
    };
    this.q("#refresh").onclick = () => this.load(true);
    this.q("input").oninput = this.q("#limit").onchange = () => this.draw();
  }
  set narrow(v) {
    this.q("ha-menu-button").narrow = v;
  }
  set hass(h) {
    this.h = h;
    this.q("ha-menu-button").hass = h;
    this.buttons();
    if (!this.started) {
      this.started = true;
      this.load(false);
    }
  }
  async load(refresh) {
    this.q("#refresh").disabled = true;
    this.status.textContent = "Reading stock and recipes…";
    this.data = null;
    this.q("section").replaceChildren();
    try {
      this.data = await this.h.callWS({
        type: "pantrymatch/suggestions",
        refresh,
      });
      this.draw();
    } catch {
      this.status.textContent =
        "Could not load stock or recipes. Check connections and refresh.";
    } finally {
      this.q("#refresh").disabled = false;
    }
  }
  destination() {
    const id = this.data?.default_list;
    const entity = this.h.states[id];
    return entity && (entity.attributes.supported_features & 1) && !['unknown','unavailable'].includes(entity.state) ? id : '';
  }
  buttons() {
    for (const btn of this.shadowRoot.querySelectorAll(".add"))
      btn.disabled =
        !!this.busy ||
        !this.destination() ||
        !btn.parentNode.querySelector("input:checked");
  }
  draw() {
    if (!this.data) return;
    const { meals, stock, skipped } = this.data;
    const limit = this.q("#limit").value;
    const search = key(this.q("input").value);
    const active = Number(Boolean(search)) + Number(limit !== "all");
    this.q("#filters").textContent = active ? `Filters (${active})` : "Filters";
    const shown = meals.filter(
      (m) =>
        (limit === "all" || m.missing.length <= Number(limit)) &&
        key(m.title).includes(search),
    );
    this.status.textContent =
      `${Math.min(this.data.result_count ?? 3, shown.length)} of ${meals.length} recipes · ${stock} stocked products.` +
      (!stock ? " No stock reported. Check before shopping." : "") +
      (skipped ? ` ${skipped} skipped: incomplete ingredients.` : "");
    const out = this.q("section");
    out.replaceChildren();
    for (const m of shown.slice(0, this.data.result_count ?? 3)) {
      const card = el("ha-card");
      const link = el("a");
      if (/^https?:\/\//i.test(m.url)) { link.href=m.url; link.target="_blank"; link.rel="noopener noreferrer"; }
      if (m.image) { const img=el("img"); img.alt=""; img.onerror=()=>img.remove(); img.src=m.image; link.append(img); }
      link.append(el("h2", m.title));
      const n = m.missing.length;
      const badge = el(
        "span",
        n ? `${n} missing` : "All ingredients listed in stock",
      );
      badge.className = n ? "badge" : "badge ready";
      card.append(
        badge,
        link,
        el("p", `In stock: ${m.have.join(", ") || "None matched"}`),
      );
      if(m.soon?.length)card.append(el("p","Use soon: "+m.soon.join(", ")));
      if (n) {
        const details = el("details");
        const group = el("fieldset");
        group.append(el("legend", "Select ingredients to add"));
        details.append(
          el("summary", `Review missing: ${m.missing.join(", ")}`),
          group,
        );
        for (const item of m.missing) {
          const label = el("label"),
            box = el("input");
          box.type = "checkbox";
          box.value = item;
          box.checked = true;
          box.onchange = () => this.buttons();
          label.append(box, item);
          group.append(label);
        }
        const add = el("button", "Add selected to list");
        add.className = "add";
        const result = el("p");
        result.setAttribute("role", "status");
        add.onclick = () => this.add(group, result);
        details.append(add, result);
        card.append(details);
      }
      if (m.slug && m.have.length && this.h.user?.is_admin) {
        const made=el("button","I made this"); made.setAttribute("aria-label",`I made this: ${m.title}`);
        made.onclick=()=>this.cook(m,made); card.append(made);
      }
      out.append(card);
    }
    this.buttons();
  }
  async cook(m,button) {
    button.disabled=true;
    const request={type:"pantrymatch/cook",recipe:m.slug};
    const form=el("form"); button.after(form);
    const close=()=>{form.remove();button.disabled=false;button.focus()};
    try {
      const {rows,token}=await this.h.callWS(request);
      if(!rows.length){close();this.notice.textContent="No exact stock matches. Nothing deducted.";return;}
      form.append(el("p","Enter amounts used in Grocy units. Leave unused items blank. Only exact matches are shown."));
      for(const row of rows){
        const label=el("label",`${row.name} (${row.available} ${row.unit} available)`);
        const input=el("input"); input.type="number";input.min="0";input.max=row.available;input.step="any";input.name=row.id;label.append(input);form.append(label);
      }
      const save=el("button","Deduct from Grocy"), cancel=el("button","Cancel");save.type="submit";cancel.type="button";cancel.onclick=close;
      form.append(save,cancel);form.querySelector("input").focus();
      form.onsubmit=async e=>{
        e.preventDefault();if(save.disabled)return;
        const amounts=Object.fromEntries([...new FormData(form)].filter(([,n])=>Number(n)>0).map(([id,n])=>[id,Number(n)]));
        if(!Object.keys(amounts).length){this.notice.textContent="Enter an amount first.";return;}
        save.disabled=cancel.disabled=true;
        try {const {done}=await this.h.callWS({...request,token,amounts});close();await this.load(true);this.notice.textContent=`Deducted: ${done.join(", ")}`;}
        catch(err){close();this.notice.textContent=err.message||"Check Grocy before retrying.";}
      };
    } catch(err){close();this.notice.textContent=err.message||"Cannot review stock.";}
  }
  async add(group, result) {
    const id = this.destination();
    if (!id || this.busy) return;
    const boxes = [...group.querySelectorAll("input:checked")];
    this.busy = true;
    this.buttons();
    let added = 0,
      skipped = 0;
    result.textContent = "Checking the list…";
    const target = { entity_id: id };
    try {
      const { response } = await this.h.callWS({
        type: "call_service",
        domain: "todo",
        service: "get_items",
        service_data: { status: ["needs_action"] },
        target,
        return_response: true,
      });
      const existing = new Set(response[id].items.map((x) => key(x.summary)));
      for (const box of boxes) {
        if (existing.has(key(box.value))) skipped++;
        else {
          await this.h.callService(
            "todo",
            "add_item",
            { item: box.value },
            target,
          );
          existing.add(key(box.value));
          added++;
        }
        box.checked = false;
      }
      result.textContent = `${added} added to ${id}. ${skipped} already on the list.`;
    } catch {
      result.textContent = `Stopped after ${added} confirmed additions. Check ${id} before retrying.`;
    } finally {
      this.busy = false;
      this.buttons();
      if (!result.isConnected) this.notice.textContent = result.textContent;
    }
  }
}
if (!customElements.get("pantrymatch-panel"))
  customElements.define("pantrymatch-panel", PantryMatch);