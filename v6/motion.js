// Add to the existing paused GSAP timeline. Pass actual elements in reading order.
function paletteBeat(timeline, mode, items, cue, span, accent) {
  const nodes = Array.from(items);
  if (!nodes.length || !Number.isFinite(cue) || cue < 0 ||
      !Number.isFinite(span) || span <= 0 || !/^#[a-f0-9]{6}$/i.test(accent) ||
      !['highlight','compare','reveal'].includes(mode)) throw Error('Invalid beat');
  const step = span / nodes.length;
  nodes.forEach((node, i) => {
    const at = cue + step * i;
    if (mode === 'highlight') {
      timeline.fromTo(node, {boxShadow:'inset 0 0 0 transparent'},
        {boxShadow:'inset 0 -0.09em 0 '+accent,duration:step*.6,ease:'power2.out',immediateRender:false},at);
    } else {
      const start = mode === 'compare' ? {xPercent:i%2 ? -7:7} : {yPercent:12};
      timeline.fromTo(node,{...start,opacity:0},
        {opacity:1,xPercent:0,yPercent:0,duration:step*.85,ease:'power2.out'},at);
    }
  });
  return timeline;
}
if (typeof module !== 'undefined') module.exports = paletteBeat;
