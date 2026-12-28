// Render the approved two-style SVGs with EB Garamond loaded, to PNG at 2x. Usage: node rasterize.js
const {chromium}=require('playwright'); const fs=require('fs'); const path=require('path');
const FD='/tmp/fonts/package'; const SRC='/mnt/project-files/figures/two-styles-2026-12-26/svg';
let css='';
for (const w of ['400','500','600','700']) for (const st of ['','-italic']) {
  const f=`${FD}/${w}${st}.css`; if (fs.existsSync(f)) css+=fs.readFileSync(f,'utf8').replace(/\.\/files\//g,'file://'+FD+'/files/');
}
(async()=>{
  const b=await chromium.launch(); const p=await b.newPage({deviceScaleFactor:2});
  const ONLY=(process.env.ONLY||'').split(',').filter(Boolean);
  for (const f of fs.readdirSync(SRC).filter(f=>f.endsWith('.svg')&&(!ONLY.length||ONLY.includes(f.replace(/-(coffee-table|textbook)\.svg$/,''))))) {
    let svg=fs.readFileSync(path.join(SRC,f),'utf8').replace(/<metadata>[\s\S]*?<\/metadata>/g,'');
    const m=svg.match(/viewBox=['"]([\d.\s-]+)['"]/); const [,, w, h]=m[1].trim().split(/\s+/).map(Number);
    await p.setViewportSize({width:Math.ceil(w), height:Math.ceil(h)});
    fs.writeFileSync('/tmp/raster.html',`<html><head><meta charset="utf-8"><style>${css} html,body{margin:0;padding:0;background:transparent} svg{display:block;width:${w}px;height:${h}px}</style></head><body>${svg}</body></html>`);
    await p.goto('file:///tmp/raster.html',{waitUntil:'load'});
    await p.evaluate(async()=>{await Promise.all([...document.fonts].map(f=>f.load().catch(()=>0)));await document.fonts.ready;});
    await p.waitForTimeout(150);
    const ok=await p.evaluate(()=>document.fonts.check("16px 'EB Garamond'"));
    const style=f.includes('coffee-table')?'night':'ivory';
    const out=`/root/work/figs2/${style}/${f.replace(/-(coffee-table|textbook)\.svg$/,'')}.png`;
    await p.screenshot({path:out, omitBackground:true});
    console.log(f, w+'x'+h, ok?'font ok':'FONT MISSING');
  }
  await b.close();
})();
