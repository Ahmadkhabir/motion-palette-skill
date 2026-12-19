// Timeline values in seconds. Clamp interpolation at the ends.
export function span(t,start,end){
  if(end<=start) return Number(t>=end)
  return Math.min(1, Math.max(0,(t-start)/(end-start)))
}
export function ease(x){return x*x*(3-2*x)}
export function spring(t){
  const x=9*Math.max(0,t)
  return 1-(1+x)*Math.exp(-x)
}
export function keys(t,points){
  if(!points.length) throw Error("Missing keyframes")
  for(let i=1;i<points.length;i++){
    const [a,v]=points[i-1], [b,w]=points[i]
    if(t<=b) return v+(w-v)*ease(span(t,a,b))
  }
  return points.at(-1)[1]
}
