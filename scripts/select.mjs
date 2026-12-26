// Offline retrieval. The agent checks source material and editorial fit next.
import { readFileSync } from 'node:fs'
const index = readFileSync(new URL('../references/index.md',import.meta.url),'utf8')
import {pathToFileURL} from 'node:url'
export function rank(topic,history=''){
if(!topic?.trim()) throw Error('Provide a topic and optionally comma-separated recent card IDs')
const words = s=>new Set(s.toLowerCase().normalize('NFKD').replace(/\p{M}|ـ/gu,'')
 .split(/[^\p{L}\p{N}]+/u).map(x=>x.replace(/^(?:وال|ال)(?=.{3})/u,''))
 .filter(x=>x.length>1&&!/^(the|and|for|on|to|of|an|with|عن|من|في|اعمل|فيديو|بوست|ريل|ازاي|على|video|post|create|reel)$/.test(x)))
const q=words(topic), recent=history.split(',').map(x=>x.trim()).slice(0,5)
const cards=[...index.matchAll(/^- (\d+) \[([\w-]+)\].*? \| (.*?) \| (.+)$/gm)].map(([,n,id,use,tags])=>({n,id,use,tokens:words(id+' '+tags),body:words(use)}))
if(cards.length!==100) throw Error('Incomplete card index')
const ranked=cards.map(({id,n,use,tokens,body})=>{
 const matched=[...q].filter(w=>tokens.has(w)||body.has(w))
 const raw=matched.reduce((v,w)=>v+(tokens.has(w)?4:2),0)
 return {id,n,use,matched,score:topic.trim()===id?999:raw*(recent.includes(id)?.55:1),path:'references/cards/'+id+'.md'}
}).filter(c=>c.score>0).sort((a,b)=>b.score-a.score)
return {mode:ranked.length?'shortlist':'read-index',cards:ranked.slice(0,3)}
}
if(process.argv[1] && pathToFileURL(process.argv[1]).href===import.meta.url) console.log(JSON.stringify(rank(...process.argv.slice(2)),null,2))
