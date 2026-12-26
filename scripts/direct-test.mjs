import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {spawnSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
const job=JSON.parse(readFileSync(new URL('../examples/timed.json',import.meta.url)))
function run(j,history=[]){
 return spawnSync(process.execPath,[fileURLToPath(new URL('direct.mjs',import.meta.url))],{input:JSON.stringify({job:j,history}),encoding:'utf8'})
}
const s=JSON.parse(run(job).stdout)
assert.equal(s[1].mode,'flow')
assert.equal(s[1].end,6)
assert.equal(s[1].card,'ai-agent-flow')
assert.equal(new Set(s.map(b=>b.card)).size,3)
assert.notEqual(run({...job,duration:5}).status,0)
assert.notEqual(run({...job,scenes:[{start:0,head:'Test',card:'missing'}]}).status,0)
const first={...job,scenes:[{start:0,head:'رسالة العميل'}]}
assert.equal(JSON.parse(run(first).stdout)[0].mode,'chat')
assert.notEqual(JSON.parse(run(first,[{opening:'chat',cards:[]}]).stdout)[0].mode,'chat')
console.log('Passed scene routing, timestamps, errors and opening variation')
