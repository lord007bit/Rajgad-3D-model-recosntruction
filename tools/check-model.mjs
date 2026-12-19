import fs from 'node:fs'
import assert from 'node:assert/strict'
import validator from 'gltf-validator'

const base = 'public/assets/'
const file = fs.readFileSync(base + 'rajgad_fort_historical.glb')
assert.equal(file.subarray(0, 4).toString(), 'glTF')
assert.equal(file.readUInt32LE(8), file.length)
const doc = JSON.parse(file.subarray(20, 20 + file.readUInt32LE(12)))
const stats = JSON.parse(fs.readFileSync(base + 'model-statistics.json'))
const records = JSON.parse(fs.readFileSync(base + 'structure-inventory.json'))
assert.equal(file.length, stats.sizeBytes)
assert.equal(doc.cameras.length, 5)
assert.equal(records.length, stats.inventoryEntries)
assert.ok(doc.images.every(img => img.bufferView !== undefined && !img.uri))
assert.ok(doc.buffers.every(buffer => !buffer.uri))
assert.ok(records.every(record => doc.nodes[record.node].extras.inventoryId === record.id))
assert.equal(new Set(records.map(r => r.id)).size, records.length)
const triangles = doc.nodes.reduce((n, node) => n + (node.mesh === undefined ? 0 : doc.meshes[node.mesh].primitives.reduce((sum, prim) => sum + doc.accessors[prim.indices].count / 3, 0)), 0)
assert.equal(triangles, stats.triangles)
const result = await validator.validateBytes(new Uint8Array(file), { uri: stats.filename, maxIssues: 500 })
fs.writeFileSync(base + 'gltf-validation.json', JSON.stringify(result, null, 2))
console.log('GLB validation:', result.issues.numErrors, 'errors,', result.issues.numWarnings, 'warnings,', result.issues.numInfos, 'informational notes.')
for (const issue of result.issues.messages.slice(0, 5)) console.log(issue.code, issue.message)
assert.equal(result.issues.numErrors, 0)
assert.equal(result.issues.numWarnings, 0)
console.log('Verified', triangles, 'rendered triangles;', records.length, 'inventory records;', doc.images.length, 'embedded images;', file.length, 'bytes.')