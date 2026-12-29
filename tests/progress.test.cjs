'use strict';

const assert = require('node:assert/strict');
const {parseProgress, nextTask} = require('../assets/progress.js');
const evidence = {OBS01: 'fixture', OBS02: 'live'};
const original = {version: 1, order: 'intensive', lessons: {
  OBS01: {lab: 'simulated', notes: '4/6 good', complete: false}
}};
assert.deepEqual(parseProgress(JSON.stringify(original), evidence), original);
assert.equal(nextTask(['OBS01','OBS02'], original.lessons).href, '#OBS01-assessment');
original.lessons.OBS01.complete = true;
assert.equal(nextTask(['OBS01','OBS02'], original.lessons).href, '#OBS02-lab');
assert.equal(nextTask(['OBS01'], original.lessons).href, '#capstone');
assert.throws(() => parseProgress('null', evidence));
assert.throws(() => parseProgress('{"version":1,"order":"full","lessons":{"__proto__":{}}}', evidence));
assert.throws(() => parseProgress(JSON.stringify({...original, order:'unknown'}), evidence));
original.lessons.OBS01.lab = 'live';
assert.throws(() => parseProgress(JSON.stringify(original), evidence));
original.lessons.OBS01.lab = 'simulated';
original.lessons.OBS01.notes = 'x'.repeat(8001);
assert.throws(() => parseProgress(JSON.stringify(original), evidence));
console.log('Progress: round trip, resume transitions, invalid and simulated/Live boundary');
