import assert from 'node:assert/strict'
import {readFileSync,readdirSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
import {requestEffect} from './effects.mjs'
import {spring} from './motion.mjs'
const select=(...args)=>JSON.parse(execFileSync(process.execPath,[fileURLToPath(new URL('select.mjs',import.meta.url)),...args]))
const root=new URL('../references/cards/',import.meta.url)
const files=readdirSync(root).filter(x=>x.endsWith('.md'))
assert.equal(files.length,100)
for(const f of files){
 const s=readFileSync(new URL(f,root),'utf8')
 assert.equal(s.match(/^## [1-9]\./gm)?.length,9,f)
 assert.equal(select(f.slice(0,-3)).cards[0].id,f.slice(0,-3))
}
for(const [q,id] of [['وكيل ذكاء اصطناعي','ai-agent-flow'],['إعلان وظيفة شاغرة','now-hiring'],['تعديل سيارات','garage-build-log'],['podcast clip','podcast-clip-studio'],['annual report','annual-report'],['قبل وبعد','before-after-split']])assert.equal(select(q).cards[0].id,id)
assert.equal(select('xyzxyz').mode,'read-index')
assert.ok(select('podcast','podcast-clip-studio').cards[0].score<select('podcast').cards[0].score)
assert.ok(spring(1)>.99)
let calls=0
const mock={listTools:async()=>({tools:[{name:'demo',inputSchema:{type:'object'}}]}),callTool:async()=>{calls++;return {content:[{type:'text',text:'demo'}]}}}
const plan={needed:true,approved:true,toolName:'demo'}
assert.equal((await requestEffect(null,plan)).status,'native')
assert.equal((await requestEffect(mock,{...plan,needed:false})).status,'native')
assert.equal((await requestEffect(mock,plan,()=>({}))).status,'review')
assert.equal(calls,1)
assert.equal((await requestEffect({...mock,listTools:()=>{throw Error()}},plan)).status,'native')
console.log('100 cards, six topic tests, history, fallback, Motion Palette and mock effects passed')
