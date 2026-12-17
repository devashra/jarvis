"""Gera o script JSX do acabamento no EffectCraft (brilho, vinheta, grão e lens flare na saída da bolinha)."""
import json, sys
seq, proj = sys.argv[1], sys.argv[2]
tr = json.load(open("/home/user/render/final/track.json"))
exit_f = tr["fallEnd"]
p = tr["frames"][min(exit_f + 1, 149)]
fx, fy = p["x"] * 1080, p["y"] * 1920
js = f'''
var io = new ImportOptions(new File("{seq}/f_0000.png"));
io.sequence = true;
var foot = app.project.importFile(io);
foot.mainSource.conformFrameRate = 30;
var comp = app.project.items.addComp("grade", 1080, 1920, 1, 5, 30);
var L = comp.layers.add(foot);
var g = L.Effects.addProperty("Glow");
g.property("Glow Threshold").setValue(86);
g.property("Glow Radius").setValue(30);
g.property("Glow Intensity").setValue(0.55);
var lf = L.Effects.addProperty("Lens Flare");
lf.property("Flare Center").setValue([{fx:.1f}, {fy:.1f}]);
lf.property("Lens Type").setValue(2);
var b = lf.property("Flare Brightness");
var t0 = {exit_f} / 30;
b.setValueAtTime(0, 0); b.setValueAtTime(t0 - 0.04, 0); b.setValueAtTime(t0 + 0.05, 70); b.setValueAtTime(t0 + 0.35, 25); b.setValueAtTime(5, 12);
var v = L.Effects.addProperty("Vignette");
v.property(1).setValue(38);
var n = L.Effects.addProperty("Add Grain");
n.property("Preset").setValue(2);
n.property("Viewing Mode").setValue(3);
writeLn("ok " + L.Effects.numProperties + " flare at {fx:.0f},{fy:.0f} t=" + t0);
app.project.save(new File("{proj}"));
'''
print(js)
