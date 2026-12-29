from pathlib import Path

panel = Path("custom_components/pantrymatch/frontend/panel.js").read_text()
Path("preview.html").write_text(
    """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>PantryMatch demo</title><style>body{margin:0;color-scheme:dark;background:#11191e;color:#efffff;font:16px system-ui;display:flex;flex-direction:column;height:100dvh}aside{background:#00665e;padding:10px 16px}pantrymatch-panel{min-height:0}</style><aside>Demo · Sample recipes and temporary lists only</aside><pantrymatch-panel></pantrymatch-panel><script>"""
    + panel
    + """
let prefs={inventory_url:'https://grocy.example',recipes_url:'https://mealie.example',priority:false,days:3,default_list:''};window.lists={'todo.shopping':[], 'todo.other':['Milk']};
document.querySelector('pantrymatch-panel').hass={states:Object.fromEntries(Object.keys(lists).map(entity_id=>[entity_id,{state:'0',entity_id,attributes:{friendly_name:entity_id==='todo.shopping'?'Groceries':'Weekend',supported_features:1}}])),async callWS(m){if(m.type==='pantrymatch/settings'){if(m.save)prefs=m.save;return prefs;}if(m.type==='pantrymatch/suggestions')return {stock:5,skipped:0,meals:[{title:'Tomato & basil spaghetti',have:['Spaghetti','Tomatoes','Basil'],missing:[]},{title:'Sunday pancakes',soon:prefs.priority?['Eggs (today)']:[],have:['Eggs','Flour'],missing:['Milk','Butter','Sugar']}].sort((a,b)=>(b.soon?.length||0)-(a.soon?.length||0))};const id=m.target.entity_id;return {response:{[id]:{items:lists[id].map(summary=>({summary}))}}}},async callService(domain,service,data,target){lists[target.entity_id].push(data.item)}};</script></html>"""
)
