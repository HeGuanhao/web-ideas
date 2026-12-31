// Exercise the same scene constructors and GLB decoder as the browser.
// Canvas is only needed to rasterize printed dials and the number plate.
import assert from 'node:assert/strict';
import * as T from 'three';
import {createCanvas} from '@napi-rs/canvas';
import '../src/studio.js';
import '../models/driver-web.js';
import '../models/breeze.js';
import '../src/pilot.js';
import '../src/dials.js';
import '../src/upholstery.js';
import '../src/cockpit.js';
import '../src/coachwork.js';
import '../src/roadster.js';
import '../src/fracture.js';
import '../src/sequence.js';
import '../src/objects.js';
globalThis.window=globalThis;
globalThis.document={createElement(tag){assert.equal(tag,'canvas');return createCanvas(1,1)}};
await RedlineUnpack();
const rig={look:{value:new T.Vector2()},gaze:{value:new T.Vector2()},
           sway:{value:0},pulse:{value:0},flare:{value:0}};
const studio=RedlineStudio(T,{uniforms:rig,brdf:'',rig});
const car=RedlineCar(studio);
car.root.updateMatrixWorld(true);
const glass=RedlineFracture(T);
const action=RedlineObjects(studio);
export {T,rig,studio,car,glass,action};
