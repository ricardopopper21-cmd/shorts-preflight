const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const html = fs.readFileSync(path.join(__dirname, "../Shorts-Preflight.html"), "utf8");
const sources = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)];
for (const [,script] of sources) new Function(script);
const {parse,encode,inspect,repair,sync} = new Function(
  sources[0][1] + "\nreturn {parse,encode,inspect,repair,sync}"
)();
const track = [
  {start:0,end:1600,text:"Helsinki 🌲"},
  {start:1500,end:3600,text:"Rain\nagain."}
];
for (const fmt of ["SRT","VTT"]) {
  test(fmt+" retains timing, line breaks and Unicode",()=>{
    const source="\ufeff"+encode(track,fmt).replaceAll("\n","\r\n");
    assert.deepEqual(parse(source),track);
  });
}
test("repairs preserve originals and text",()=>{
  const {next,changes}=repair(track,3500);
  assert.equal(changes.length,2);
  assert.deepEqual(next.map(c=>c.end),[1500,3500]);
  assert.equal(track[0].end,1600);
  assert.deepEqual(next.map(c=>c.text),track.map(c=>c.text));
  assert.deepEqual(inspect(next,3500,20,42),[[],[]]);
});
test("rejects repairs that would erase a cue",()=>{
  assert.throws(()=>repair([track[0],track[0]],0));
  assert.throws(()=>repair(track,1000));
});
test("overlap, overrun and reading warnings",()=>{
  assert.deepEqual(inspect(track,3500,20,42),[[],["Overlap","Past cut"]]);
  assert.deepEqual(inspect([track[0]],0,2,4),[["Too fast","Long line"]]);
});
test("sort and trim out-of-order captions",()=>{
  assert.deepEqual(repair([...track].reverse(),0).next.map(c=>c.start),[0,1500]);
});
test("constant delay keeps durations",()=>{
  assert.deepEqual(sync(track,100,100).map(c=>c.end),[1700,3700]);
  assert.throws(()=>sync(track,-100,-100));
});
test("linear sync hits both anchors and scales both ends",()=>{
  const retimed=sync(track,100,250);
  assert.deepEqual(retimed.map(c=>c.start),[100,1750]);
  assert.equal(retimed[1].end,4060);
  assert.throws(()=>sync(track,5000,0));
  assert.throws(()=>sync([track[0]],0,100));
});
test("malformed input is rejected without partial imports",()=>{
  for (const bad of ["", "WEBVTT\n\nNOTE bad", "00:00.500 --> 00:01.100\n",
    "00:00.200 --> 00:00.100\nText", "00:00.500 --> 00:01.100 align:start\nText",
    "00:00.500 --> 00:01.100\nText\n00:01.100 --> 00:01.300\nNext"]) {
    assert.throws(()=>parse(bad));
  }
});
