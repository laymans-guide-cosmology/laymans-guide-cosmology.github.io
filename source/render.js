const katex=require(process.argv[2]+'/node_modules/katex');const fs=require('fs');
const eqs=JSON.parse(fs.readFileSync(process.argv[3]));const out=[];
for(const e of eqs){let h,err=null;try{h=katex.renderToString(e.latex,{displayMode:e.display!==false,throwOnError:true,strict:false,output:process.env.EQ_OUTPUT||'htmlAndMathml'})}catch(x){err=String(x.message);h=katex.renderToString(e.latex,{displayMode:e.display!==false,throwOnError:false,output:process.env.EQ_OUTPUT||'htmlAndMathml'})}out.push({id:e.id,html:h,err})}
fs.writeFileSync(process.argv[4],JSON.stringify(out));
