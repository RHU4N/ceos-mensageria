const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../..'),arduino=path.join(root,'firmware/esp32-ceos'),python=path.join(root,'firmware/wokwi-public-demo');
test('diagrama preserva o circuito original e os pinos efetivamente usados pelos dois firmwares',()=>{
 const bytes=fs.readFileSync(path.join(arduino,'diagram.json')),diagram=JSON.parse(bytes);
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),'248ce048b066985e72dc66def07e7344405a7efb5d8efdf3432688d0f5747cb1');
 assert.deepEqual(fs.readFileSync(path.join(python,'diagram.json')),bytes);
 assert.deepEqual(diagram.parts.map(p=>p.type).sort(),['board-bmp180','board-esp32-devkit-c-v4','wokwi-breadboard-half','wokwi-dht22','wokwi-pushbutton'].sort());
 const wires=diagram.connections.map(c=>c.slice(0,2).sort().join('|'));
 for(const [from,to]of[['dht1:SDA','esp:15'],['bmp1:SDA','esp:21'],['bmp1:SCL','esp:22'],['esp:5','bb1:14t.a'],['btn1:1.l','bb1:14t.d'],['btn1:2.l','bb1:12t.d'],['esp:GND.1','bb1:12t.a']])assert.ok(wires.includes([from,to].sort().join('|')));
 const sketch=fs.readFileSync(path.join(arduino,'esp32-ceos.ino'),'utf8'),demo=fs.readFileSync(path.join(python,'main.py'),'utf8');
 assert.match(sketch,/DHT dht\(15, DHT22\)/);assert.match(sketch,/Wire.begin\(21,22\)/);assert.match(sketch,/pinMode\(5,INPUT_PULLUP\)/);
 assert.match(demo,/dht.DHT22\(Pin\(15\)\)/);assert.match(demo,/SoftI2C\(sda=Pin\(21\), scl=Pin\(22\)/);assert.match(demo,/Pin\(5, Pin.IN, Pin.PULL_UP\)/);
});
test('demonstração pública mantém defaults sem credenciais e o driver original identificável',()=>{
 const config=fs.readFileSync(path.join(arduino,'config.h.example'),'utf8');
 assert.match(config,/#define CEOS_DEMO_MODE true/);assert.match(config,/#define CEOS_PRIVATE_TRANSPORT false/);
 for(const key of ['CEOS_PROVISIONING_TOKEN','CEOS_LEGACY_FUNCTION_KEY'])assert.ok(config.includes('#define '+key+' ""'));
 const driver=fs.readFileSync(path.join(python,'bmp180.py'));
 assert.equal(crypto.createHash('sha256').update(driver).digest('hex'),'c98d9c91517c6e23c3b355d687b019573c2b162d6cc09e8878e9683789300e35');
});
