const {readFileSync,writeFileSync}=require('node:fs')
const {join}=require('node:path')
const {once}=require('node:events')
const [tmp,target,preview]=process.argv.slice(2)
const job=JSON.parse(readFileSync(join(tmp,'job.json'),'utf8'))
const paint=require('./stage.cjs')(job),fps=job.fps||30,count=Math.round(job.duration*fps)
async function frame(i,poster=false){
 const t=i/fps,b=job.scenes.findLast(x=>x.start<=t)
 const file=String(job.media?.still?1:i+1).padStart(5,'0')+'.jpg'
 const frame=job.media&&(poster||b.thumbnail||['product','spot'].includes(b.mode))?readFileSync(join(tmp,file)):null
 return paint({t,frame,poster})
}
async function main(){
 writeFileSync(join(target,'cover.jpg'),await frame(Math.max(0,Math.min(count-1,Math.floor((job.cover.time||0)*fps))),true))
 if(preview){
  for(const [i,b] of job.scenes.entries())writeFileSync(join(target,String(i).padStart(2,'0')+'.jpg'),await frame(Math.floor((b.start+b.end)*fps/2)))
  return
 }
 for(let i=0;i<count;i++)if(!process.stdout.write(await frame(i)))await once(process.stdout,'drain')
}
main().catch(e=>{console.error(e);process.exitCode=1})
