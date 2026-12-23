const fs=require('fs'),path=require('path'),acorn=require('./node_modules/acorn');
const D=path.join(__dirname,'..','static','js')+'/';
let src=fs.readFileSync(D+'app.js','utf8');
const over=new Set(),asg=new Set();
const idx=fs.readFileSync(path.join(D,'..','index.html'),'utf8');
const loaded=[...idx.matchAll(/\/static\/js\/([\w./-]+\.js)/g)].map(m=>m[1]);
for(const f of loaded){ if(/^(app|i18n|icons)\.js$/.test(path.basename(f)))continue;
  const t=fs.readFileSync(D+f,'utf8'); let ast; try{ast=acorn.parse(t,{ecmaVersion:'latest'})}catch(e){console.error('parse',f,e.message);continue}
  const walk=(n,top)=>{ if(!n||typeof n.type!=='string')return;
    if(top&&n.type==='FunctionDeclaration')over.add(n.id.name);
    if(top&&n.type==='ExpressionStatement'&&n.expression.type==='AssignmentExpression'&&n.expression.left.type==='Identifier')asg.add(n.expression.left.name);
    if(n.type==='AssignmentExpression'&&n.left.type==='MemberExpression'&&n.left.object.name==='window'&&n.left.property.name)over.add(n.left.property.name);
    for(const k in n){const v=n[k]; if(Array.isArray(v))v.forEach(x=>walk(x,false)); else if(v&&typeof v.type==='string')walk(v,false)} };
  ast.body.forEach(s=>{walk(s,true)});
}
const ast=acorn.parse(src,{ecmaVersion:'latest'});
const cap=new Set(),skipL=new WeakSet();
for(const f of loaded){ if(/^(app|i18n|icons)\.js$/.test(path.basename(f)))continue; const a=acorn.parse(fs.readFileSync(D+f,'utf8'),{ecmaVersion:'latest'});
 const w=n=>{ if(!n||typeof n.type!=='string')return;
  if(n.type==='AssignmentExpression'&&n.left.type==='MemberExpression')skipL.add(n.left);
  if(n.type==='MemberExpression'&&n.object.name==='window'&&!n.computed&&!skipL.has(n))cap.add(n.property.name);
  if(n.type==='VariableDeclarator'&&n.init&&n.init.type==='Identifier')cap.add(n.init.name);
  if(n.type==='AssignmentExpression'&&n.right.type==='Identifier')cap.add(n.right.name);
  if(n.type==='AssignmentExpression'&&n.left.type==='MemberExpression')n.left._lhs=1;
  if(n.type==='MemberExpression'&&!n._lhs&&n.object.type==='Identifier'&&n.object.name==='window'&&n.property.name)cap.add(n.property.name);
  for(const k in n){const v=n[k]; if(Array.isArray(v))v.forEach(w); else if(v&&typeof v.type==='string')w(v)} }; w(a)}
const cuts=[];console.error('over',over.size,'asg',asg.size,'cap',cap.size);
const topRef=new Set();
const wr=n=>{ if(!n||typeof n.type!=='string')return; if(n.type==='Identifier')topRef.add(n.name);
  for(const k in n){const v=n[k]; if(Array.isArray(v))v.forEach(wr); else if(v&&typeof v.type==='string')wr(v)} };
for(const s of ast.body) if(s.type!=='FunctionDeclaration') wr(s);
const valRef=n=>topRef.has(n);
for(const s of ast.body) if(s.type==='FunctionDeclaration'&&(over.has(s.id.name)||asg.has(s.id.name))&&!cap.has(s.id.name)&&!valRef(s.id.name)) cuts.push([s.start,s.end,s.id.name,asg.has(s.id.name)]);
console.error('cand',ast.body.filter(s=>s.type==='FunctionDeclaration'&&(over.has(s.id.name)||asg.has(s.id.name))).length,'notcap',ast.body.filter(s=>s.type==='FunctionDeclaration'&&(over.has(s.id.name)||asg.has(s.id.name))&&!cap.has(s.id.name)).length,'cuts',cuts.length);
let out='',p=0; for(const [a,b,nm,keep] of cuts){out+=src.slice(p,a)+(keep?'var '+nm+';':'');p=b} out+=src.slice(p);
fs.writeFileSync(D+'app.js',out); console.log(cuts.map(c=>c[2]).join(','));console.log('deadjs removed',cuts.length,'funcs',src.length-out.length,'bytes');
