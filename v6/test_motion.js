const assert = require('node:assert/strict');
const beat = require('./motion.js');
for(const key of ['highlight','compare','reveal']){
  const calls=[];
  const timeline={fromTo:(...x)=>calls.push(x)};
  beat(timeline,key,['أ','ب','ج'],1,3,'#abcdef');
  assert.deepEqual(calls.map(c=>c[3]),[1,2,3]);
  assert.ok(calls.every(c=>c[3]+c[2].duration<=4));
  assert.throws(()=>beat(timeline,key,[],0,3,'#000000'));
}
