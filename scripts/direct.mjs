// Input on stdin keeps client copy out of the process list.
import {readFileSync} from 'node:fs'
import {rank} from './select.mjs'
const {job,history=[]}=JSON.parse(readFileSync(0,'utf8'))
const ids=new Set([...readFileSync(new URL('../references/index.md',import.meta.url),'utf8').matchAll(/\[([\w-]+)\]\(cards\//g)].map(m=>m[1]))
const rules=[
 [/رسالة|العميل طلب|message|chat/i,'chat','social-recap'],
 [/مقارن|قبل وبعد|versus|compare| vs /i,'compare','before-after-split'],
 [/خطو|شاشة|تطبيق|click|interface|tutorial/i,'focus','screencast-zoom'],
 [/تسلسل|وكيل|workflow|process|automation/i,'flow','ai-agent-flow'],
 [/طبقات|layers|عنصر/i,'layers','blueprint-schematic'],
 [/كاميرا|منتج|product|camera/i,'product','product-hero-turntable'],
 [/موعد|countdown|deadline/i,'timer','quiz-countdown'],
 [/نصيحة|سؤال|advice|question/i,'guide','agency-info-brand']]
const defaults={title:'swiss-poster',type:'kinetic-captions',quote:'cinematic-quote',spot:'luxury-product',...Object.fromEntries(rules.map(([,m,id])=>[m,id]))}
const recent=history.slice(-5).reverse().flatMap(h=>h.cards)
let last='',used=[]
const scenes=job.scenes.map((s,i)=>{
 const words=[s.intent,s.head,s.sub].filter(Boolean).join(' ')
 const choices=rank(words, recent.join(',')).cards
 const rule=rules.find(([r])=>r.test(words))
 const inferred=Object.keys(defaults).find(k=>defaults[k]===choices[0]?.id)
 let mode=s.mode||rule?.[1]||inferred||(!i?'title':i===job.scenes.length-1?'guide':'type')
 if(!job.media && ['product','spot'].includes(mode)){
   if(s.mode)throw Error('Provide media for '+mode)
   mode='title'
 }
 if(!Object.hasOwn(defaults,mode))throw Error('Unknown mode '+mode)
 if(!s.mode && mode===last)mode=last==='type'?'title':'type'
 if(!s.mode && !i && history.at(-1)?.opening===mode)mode=mode==='title'?'type':'title'
 const match=choices.find(c=>!used.includes(c.id))
 const card=s.card || (s.mode||rule?defaults[mode]:match?.id||defaults[mode])
 if(!ids.has(card))throw Error('Unknown card '+card)
 const end=job.scenes[i+1]?.start??job.duration
 if(!Number.isFinite(s.start)||s.start<0||(!i&&s.start!==0)||!Number.isFinite(end)||end-s.start<0.6||!s.head?.trim())throw Error('Invalid beat '+i)
 last=mode;used.push(card)
 return {...s,card,mode,end,sub:s.sub||'',items:s.items||[],reason:s.intent||rule?.[1]||'topic and pacing'}
})
if(!scenes.length)throw Error('Missing scenes')
console.log(JSON.stringify(scenes))
