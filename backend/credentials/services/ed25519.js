// Uses Node's built-in OpenSSL-backed Ed25519; private seed arrives only on stdin.
const crypto = require('node:crypto')
let input = ''
process.stdin.setEncoding('utf8')
process.stdin.on('data', chunk => { input += chunk })
process.stdin.on('end', () => {
  try {
    const request = JSON.parse(input)
    const privatePrefix = Buffer.from('302e020100300506032b657004220420', 'hex')
    const publicPrefix = Buffer.from('302a300506032b6570032100', 'hex')
    const data = Buffer.from(request.data || '', 'base64')
    let response
    if (request.action === 'public' || request.action === 'sign') {
      const seed = Buffer.from(request.seed, 'base64')
      if (seed.length !== 32) throw new Error('Invalid private seed length')
      const privateKey = crypto.createPrivateKey({ key: Buffer.concat([privatePrefix, seed]), format: 'der', type: 'pkcs8' })
      if (request.action === 'public') {
        const der = crypto.createPublicKey(privateKey).export({ format: 'der', type: 'spki' })
        response = { publicKey: der.subarray(publicPrefix.length).toString('base64') }
      } else {
        response = { signature: crypto.sign(null, data, privateKey).toString('base64') }
      }
    } else if (request.action === 'verify') {
      const publicKey = Buffer.from(request.publicKey, 'base64')
      if (publicKey.length !== 32) throw new Error('Invalid public key length')
      const key = crypto.createPublicKey({ key: Buffer.concat([publicPrefix, publicKey]), format: 'der', type: 'spki' })
      response = { valid: crypto.verify(null, data, key, Buffer.from(request.signature, 'base64')) }
    } else {
      throw new Error('Unknown action')
    }
    process.stdout.write(JSON.stringify(response))
  } catch (_) {
    process.stderr.write('Ed25519 operation failed')
    process.exitCode = 1
  }
})
