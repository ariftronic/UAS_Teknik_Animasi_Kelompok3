// Jalankan di Adobe Animate setelah python tools/pulihkan_fla.py dan node tools/siapkan_animate.cjs.
var toolsDir = fl.scriptURI.substring(0, fl.scriptURI.lastIndexOf("/") + 1);
var root = toolsDir.replace(/tools\/$/, "");
var out = root + "out/";
var log = [];
var doc;

function layer(timeline, name) {
    timeline.currentLayer = 0;
    timeline.addNewLayer(name, "normal", true);
    timeline.currentLayer = 0;
    timeline.setSelectedLayers(0, true);
}

function key(timeline, index) {
    timeline.currentFrame = index;
    if (index > 0) timeline.insertBlankKeyframe(index);
    timeline.currentFrame = index;
    doc.selectNone();
}

function tambah(e) {
    var tl = doc.getTimeline(), frame = tl.layers[tl.currentLayer].frames[tl.currentFrame];
    var sebelum = frame.elements.length;
    doc.selectNone();
    doc.library.addItemToDocument({x: 0, y: 0}, e.n);
    var picked = doc.selection;
    if (picked && picked.length === 1) return picked[0];
    // seleksi kadang kosong (Animate 2023 sesekali memunculkan peringatan "OLE"): ambil elemen baru di frame ini
    var els = tl.layers[tl.currentLayer].frames[tl.currentFrame].elements;
    if (els.length > sebelum && els[els.length - 1].libraryItem && els[els.length - 1].libraryItem.name === e.n) return els[els.length - 1];
    return null;
}

function symbol(e) {
    var item = null;
    for (var coba = 0; coba < 3 && !item; coba++) item = tambah(e);
    if (!item) throw "Seleksi simbol: " + e.n;
    var m = e.m;
    item.matrix = {a:m[0], b:m[1], c:m[2], d:m[3], tx:m[4], ty:m[5]};
    if (e.a !== undefined) {
        item.colorMode = "alpha";
        item.colorAlphaPercent = e.a * 100;
    }
    doc.selectNone();
}

function rectangle(r, color) {
    doc.setFillColor(color);
    doc.addNewRectangle({left:r[0], top:r[1], right:r[0]+r[2], bottom:r[1]+r[3]}, 0);
    doc.selectNone();
}

function text(value, box, size) {
    doc.addNewText(box, value);
    // teks baru tidak terseleksi di Animate 2023: atur langsung objek teks terakhir di frame ini
    var tl = doc.getTimeline(), els = tl.layers[tl.currentLayer].frames[tl.currentFrame].elements;
    var t = els[els.length - 1];
    gayaTeks(t, size);
    t.x = (box.left + box.right) / 2 - t.width / 2; // kotak teks menyesuaikan isi, jadi ditengahkan manual
    doc.selectNone();
}

function gayaTeks(t, size) {
    t.setTextAttr("face", "Segoe UI");
    t.setTextAttr("size", size);
    t.setTextAttr("fillColor", "#FFFFFF");
    t.setTextAttr("alignment", "center");
}

function lengthen(timeline, duration) {
    var frames = timeline.layers[0].frames.length;
    if (frames < duration) timeline.insertFrames(duration - frames, false, frames - 1);
}

try {
    var scenes = eval("(" + FLfile.read(out + "timeline_animate.json") + ")");
    // dokumen sisa percobaan gagal ditutup tanpa disimpan, supaya sumber dibuka bersih
    // (filter nama dokumen tidak selalu menutup sisa percobaan gagal, jadi semua dokumen ditutup)
    while (fl.documents.length) fl.closeDocument(fl.documents[0], false);
    doc = fl.openDocument(out + "One_For_All_Sumber_Pulih.fla");
    if (!doc) throw "Salinan sumber tidak bisa dibuka";
    var originals = doc.timelines.length;
    var imported = {};
    for (var s = 0; s < scenes.length; s++) {
        var scene = scenes[s];
        for (var l = 0; l < scene.layers.length; l++) {
            var keys = scene.layers[l].keys;
            for (var k = 0; k < keys.length; k++) {
                var elements = keys[k].elements;
                for (var j = 0; j < elements.length; j++) {
                    var asset = elements[j].n;
                    if (!asset || imported[asset]) continue;
                    if (!doc.library.itemExists(asset)) {
                        doc.importFile(root + "public/aset/" + encodeURIComponent(asset), true, false, false);
                        if (!doc.library.itemExists(asset)) throw "Impor gagal: " + asset;
                    }
                    imported[asset] = true;
                }
            }
        }
        doc.editScene(doc.timelines.length - 1);
        var jumlah = doc.timelines.length;
        doc.addNewScene("Revisi_" + scene.name); // nilai balik tidak andal di Animate 2023: cek jumlah scene
        if (doc.timelines.length !== jumlah + 1) {
            var ada = [];
            for (var q = 0; q < doc.timelines.length; q++) ada.push(doc.timelines[q].name);
            throw "Gagal membuat " + scene.name + " (scene: " + ada.join(",") + ")";
        }
        doc.editScene(jumlah);
        var tl = doc.getTimeline();
        for (l = scene.layers.length - 1; l >= 0; l--) {
            var track = scene.layers[l];
            layer(tl, track.name);
            for (k = 0; k < track.keys.length; k++) {
                var item = track.keys[k];
                key(tl, item.i);
                for (j = 0; j < item.elements.length; j++) {
                    var e = item.elements[j];
                    if (e.rect) rectangle(e.rect, e.warna);
                    else symbol(e);
                }
            }
            lengthen(tl, scene.duration);
        }
        tl.deleteLayer(scene.layers.length);
        for (l = 0; l < scene.layers.length; l++) {
            if (scene.layers[l].mask) tl.layers[l].layerType = "mask";
            if (scene.layers[l].parent !== null) tl.layers[l].layerType = "masked";
        }
        if (scene.subtitles.length) {
            layer(tl, "Subtitle");
            for (k = 0; k < scene.subtitles.length; k++) {
                var cue = scene.subtitles[k];
                key(tl, cue.start);
                rectangle([205, 927, 1510, 105], "#27323F");
                text(cue.text, {left:230, top:944, right:1690, bottom:1022}, 35);
                if (cue.end < scene.duration) key(tl, cue.end);
            }
            lengthen(tl, scene.duration);
        }
        if (scene.name === "Kartu_Akhir") {
            layer(tl, "Kredit Audio");
            key(tl, 20);
            text("Musik: Cartoon Suspense – tyops (CC BY 4.0) • Scheming Weasel – Kevin MacLeod (CC BY 3.0)\nGentle beautiful piano – kjartan_abel (CC BY 4.0) • Suara tokoh: ElevenLabs • KREDIT_AUDIO.txt", {left:370, top:1013, right:1550, bottom:1068}, 18);
            lengthen(tl, scene.duration);
        }
        var audioName = scene.audio.replace(/^.*\//, "");
        doc.importFile(out + scene.audio, true, false, false);
        if (!doc.library.itemExists(audioName)) throw "Impor audio gagal: " + scene.audio;
        layer(tl, "Audio");
        key(tl, 0);
        tl.layers[0].frames[0].soundName = audioName;
        tl.layers[0].frames[0].soundSync = "stream";
        lengthen(tl, scene.duration);
        if (tl.frameCount !== scene.duration) throw "Durasi scene: " + scene.name + " " + tl.frameCount;
        log.push(scene.name + " " + tl.frameCount);
    }
    while (originals > 0) {
        doc.editScene(0);
        doc.deleteScene();
        originals--;
    }
    for (s = 0; s < scenes.length; s++) {
        doc.timelines[s].name = scenes[s].name; // renameScene() diam-diam gagal di Animate 2023
    }
    doc.editScene(0);
    // C: sempit: simpan di D: dulu, lalu salin ke out/ (cp D:/remotion-tmp/One_For_All_Revisi.fla out/)
    var target = FLfile.exists("file:///D|/remotion-tmp") ? "file:///D|/remotion-tmp/One_For_All_Revisi_" + new Date().getTime() + ".fla" : out + "One_For_All_Revisi.fla"; // nama unik: FLA lama yg masih terbuka tidak menghalangi simpan
    if (!fl.saveDocument(doc, target)) throw "Simpan gagal";
    fl.closeDocument(doc, false);
    doc = fl.openDocument(target);
    if (!doc || doc.timelines.length !== scenes.length) throw "Gagal buka ulang FLA revisi";
    for (s = 0; s < scenes.length; s++) {
        var saved = doc.timelines[s];
        if (saved.name !== scenes[s].name || saved.frameCount !== scenes[s].duration ||
            !saved.layers[0].frames[0].soundName) throw "Cek buka ulang gagal: " + scenes[s].name;
    }
    log.push("FLA tersimpan dan dibuka ulang.");
} catch (error) {
    log.push("GAGAL: " + error);
    if (doc) fl.closeDocument(doc, false); // jangan tinggalkan scene setengah jadi untuk percobaan berikutnya
}
FLfile.write(out + "rakit_fla_log.txt", log.join("\n"));
