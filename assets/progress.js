'use strict';

function parseProgress(raw, evidence) {
  const data = JSON.parse(raw);
  const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  if (!object(data) || data.version !== 1 || !object(data.lessons) ||
      Object.keys(data).length !== 3 || !['full','intensive'].includes(data.order) || !Object.entries(data.lessons).every(([id, entry]) =>
        Object.hasOwn(evidence, id) && object(entry) && Object.keys(entry).length === 3 &&
        typeof entry.complete === 'boolean' && typeof entry.notes === 'string' &&
        entry.notes.length <= 8000 && ['pending','simulated','live'].includes(entry.lab) &&
        !(entry.lab === 'live' && evidence[id] === 'fixture'))) {
    throw new Error('Invalid progress backup');
  }
  return data;
}

function nextTask(order, lessons) {
  const id = order.find(chapter => !lessons[chapter]?.complete);
  if (!id) return {href: '#capstone', label: 'Resume: integrated incident'};
  return lessons[id]?.lab && lessons[id].lab !== 'pending'
    ? {href: '#' + id + '-assessment', label: 'Resume: answer ' + id + ' transfer problem'}
    : {href: '#' + id + '-lab', label: 'Resume: run ' + id + ' experiment'};
}

if (typeof module !== 'undefined') module.exports = {parseProgress, nextTask};
