const el = (tag, text) => {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  return n;
};
const key = (x) => x.trim().toLowerCase().replace(/\s+/g, " ");
class PantryMatch extends HTMLElement {
  constructor() {
    super();
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `
<style>
:host{display:block;height:100%;overflow:auto;background:var(--primary-background-color,#11191e);color:var(--primary-text-color,#f5fafc);font-family:var(--ha-font-family-body,Roboto,system-ui,sans-serif);font-size:16px;line-height:1.5;overflow-wrap:anywhere;--accent:var(--primary-color,#79dfcd)}
*{box-sizing:border-box}header,.row{display:flex;align-items:center;gap:12px;flex-wrap:wrap}header{padding:10px 16px;background:var(--app-header-background-color,#1c292f);color:var(--app-header-text-color,inherit)}h1,h2,p{margin:0}h1{font-size:1.25em;flex:1}svg{width:38px;height:38px}main{max-width:900px;margin:auto;padding:20px 16px 80px}h2{font-size:1.15em}ha-card{display:block;padding:20px;margin-top:14px;border-radius:var(--ha-card-border-radius,14px);background:var(--ha-card-background,var(--card-background-color,#1d292e));border:1px solid var(--divider-color,#394b50)}button,select,input{font:inherit;max-width:100%;min-height:44px;border-radius:10px;padding:7px 12px;background:var(--card-background-color,#233238);color:var(--primary-text-color,#fff);border:1px solid var(--secondary-text-color,#a0b6bd)}button,select,summary,label{cursor:pointer}button{font-weight:600}button:disabled{opacity:.55;cursor:default}button.add{background:#00685e;color:white;border:1px solid #78d6bd;margin-top:12px}label{display:flex;align-items:center;gap:10px;min-height:44px}input[type=checkbox]{width:22px;height:22px;min-height:0;flex-shrink:0;accent-color:var(--accent)}input[type=search]{flex:1;min-width:10em}.row{margin:16px 0}summary{padding:12px 0;font-weight:600}p{margin-top:8px}fieldset{border:0;padding:0;margin:0;min-width:0}legend{font-weight:600}*:focus-visible{outline:3px solid var(--accent);outline-offset:3px}.badge{display:inline-block;padding:3px 10px;border-radius:18px;border:1px solid currentColor;font-size:.9em;margin-bottom:8px}.ready{background:#b8f4d3;color:#103827}#list{width:100%}#notice{font-weight:600}#status{color:var(--secondary-text-color,#c1d1d6)}
[hidden]{display:none!important}form{max-width:680px;margin:auto;padding:16px}form label{display:block;margin:16px 0}form input:not([type=checkbox]),form select{width:100%;box-sizing:border-box}</style><header><ha-menu-button></ha-menu-button><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128" aria-hidden="true"><rect width="128" height="128" rx="32" fill="#00665e"/><path fill="#aff3bc" d="M62 52Q26 52 28 20Q62 20 62 52M67 51Q65 12 104 15Q104 51 67 51"/><path fill="white" d="M15 59H113Q109 93 81 102V109H47V102Q19 93 15 59"/><path d="M47 77L59 88L81 67" fill="none" stroke="#00665e" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg><h1>PantryMatch</h1><button id="settings">Settings</button><button id="refresh">Refresh</button></header>
<main><h2>What can I cook?</h2><p>Matches check ingredient names, not quantities. Check dates before cooking.</p>
<div class="row"><input type="search" placeholder="Find a recipe" aria-label="Find a recipe"><select aria-label="Missing ingredients" id="limit"><option value="all">All recipes</option><option value="0">Nothing missing</option><option value="1">Up to 1 missing</option><option value="3">Up to 3 missing</option></select></div>
<label for="list">To-do list for missing ingredients</label><select id="list"></select>
<p id="notice" role="status"></p><p id="status" role="status"></p><section aria-label="Meal suggestions"></section></main><form hidden><h2 tabindex="-1">PantryMatch settings</h2>
<p>Leave credentials blank to keep them. Changing a URL requires a new credential.</p>
<fieldset><legend>Services</legend>
<label>Grocy URL<input type="url" required id="inventory_url"></label>
<label>Grocy API key<input type="password" autocomplete="new-password" id="inventory_key"></label>
<label>Mealie URL<input type="url" required id="recipes_url"></label>
<label>Mealie token<input type="password" autocomplete="new-password" id="recipes_key"></label></fieldset>
<label>Default to-do list<select id="default_list"></select></label>
<label><input type="checkbox" id="priority"> Prioritize stock expiring soon</label>
<label>Days ahead (1–30)<input id="days" type="number" required min="1" max="30"></label>
<p id="message" role="status"></p><button type="submit">Save settings</button> <button type="button" id="cancel">Cancel</button></form>`;
    this.q = (s) => root.querySelector(s);
    this.list = this.q("#list");
    this.status = this.q("#status");
    this.notice = this.q("#notice");
    this.q("#refresh").onclick = () => this.load(true);
    this.q("input").oninput = this.q("#limit").onchange = () => this.draw();
    this.list.onchange = () => this.buttons();
    const form=this.q('form'), settings=this.q('#settings'), cancel=this.q('#cancel');
    const submit=form.querySelector('[type=submit]'), message=this.q('#message');
    const view=open=>{
      this.q('main').hidden=open; form.hidden=!open;
      settings.hidden=this.q('#refresh').hidden=open;
      (open?form.querySelector('h2'):settings).focus();
      form.reset();
    };
    cancel.onclick=()=>view(false);
    settings.onclick=async()=>{
      view(true); submit.disabled=true; message.textContent='Loading settings…';
      try {
        const prefs=await this.h.callWS({type:'pantrymatch/settings'});
        this.q('#default_list').replaceChildren(...Array.from(this.list.options,o=>o.cloneNode(true)));
        for(const key of ['inventory_url','recipes_url','days','default_list']) this.q('#'+key).value=prefs[key];
        this.q('#priority').checked=prefs.priority;
        message.textContent=''; submit.disabled=false;
      } catch(e){message.textContent=e.message||'Could not load settings.';}
    };
    form.onsubmit=async e=>{
      e.preventDefault(); submit.disabled=cancel.disabled=true; message.textContent='Saving…';
      const save={priority:this.q('#priority').checked,days:this.q('#days').valueAsNumber};
      for(const key of ['inventory_url','recipes_url','inventory_key','recipes_key','default_list'])save[key]=this.q('#'+key).value.trim();
      try {
        const prefs=await this.h.callWS({type:'pantrymatch/settings',save});
        this.list.value=prefs.default_list; view(false); this.load(false);
      } catch(err){message.textContent=err.message||'Could not save settings.';}
      finally{submit.disabled=cancel.disabled=false;}
    };
  }
  set narrow(v) {
    this.q("ha-menu-button").narrow = v;
  }
  set hass(h) {
    this.h = h;
    this.q("ha-menu-button").hass = h;
    const lists = Object.values(h.states)
      .filter(
        (s) =>
          s.entity_id.startsWith("todo.") &&
          s.attributes.supported_features & 1 &&
          !["unavailable", "unknown"].includes(s.state),
      )
      .map((s) => [s.entity_id, s.attributes.friendly_name || s.entity_id]);
    const sig = JSON.stringify(lists);
    if (this.sig !== sig) {
      this.sig = sig;
      const old = this.list.value;
      this.list.replaceChildren(
        new Option(
          lists.length ? "Choose a list" : "No writable lists available",
          "",
        ),
        ...lists.map(([id, name]) => new Option(`${name} (${id})`, id)),
      );
      this.list.value = lists.some(([id]) => id === old) ? old : "";
      this.buttons();
    }
    if (!this.started) {
      this.started = true;
      this.h.callWS({type:'pantrymatch/settings'}).then(p=>{if(!this.list.value && p.default_list){this.list.value=p.default_list;this.buttons();}}).catch(()=>{});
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
  buttons() {
    for (const btn of this.shadowRoot.querySelectorAll(".add"))
      btn.disabled =
        !!this.busy ||
        !this.list.value ||
        !btn.parentNode.querySelector("input:checked");
  }
  draw() {
    if (!this.data) return;
    const { meals, stock, skipped } = this.data;
    const limit = this.q("#limit").value;
    const search = key(this.q("input").value);
    const shown = meals.filter(
      (m) =>
        (limit === "all" || m.missing.length <= Number(limit)) &&
        key(m.title).includes(search),
    );
    this.status.textContent =
      `${shown.length} of ${meals.length} recipes · ${stock} stocked products.` +
      (!stock ? " No stock reported. Check before shopping." : "") +
      (skipped ? ` ${skipped} skipped: incomplete ingredients.` : "");
    const out = this.q("section");
    out.replaceChildren();
    for (const m of shown) {
      const card = el("ha-card");
      const n = m.missing.length;
      const badge = el(
        "span",
        n ? `${n} missing` : "All ingredients listed in stock",
      );
      badge.className = n ? "badge" : "badge ready";
      card.append(
        badge,
        el("h2", m.title),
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
      out.append(card);
    }
    this.buttons();
  }
  async add(group, result) {
    const id = this.list.value;
    if (!id || this.busy) return;
    const boxes = [...group.querySelectorAll("input:checked")];
    this.busy = true;
    this.list.disabled = true;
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
      this.list.disabled = false;
      this.buttons();
      if (!result.isConnected) this.notice.textContent = result.textContent;
    }
  }
}
if (!customElements.get("pantrymatch-panel"))
  customElements.define("pantrymatch-panel", PantryMatch);