// The listeners of the box's measuring (stage 6, phase 1). On this computer only:
//  - http and ws on 127.0.0.1:47801: logs every request and socket, and serves the positive control at
//    /control/ (the fixture's own files with "jfbox-" turned into "jfctl-", and no content policy);
//  - TURN over TCP on 127.0.0.1:47802: logs every connection;
//  - STUN over UDP on 127.0.0.1:47803: logs every datagram.
// Usage: node listener.mjs [log file]. Every line is also printed. Nothing else is read or written.
import dgram from 'node:dgram'
import fs from 'node:fs'
import http from 'node:http'
import net from 'node:net'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const HOST = '127.0.0.1'
const PLUGIN = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'plugin')
const logFile = process.argv[2]
const TYPES = { '.css': 'text/css', '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' }

function log(line) {
  const stamped = `${new Date().toISOString()} ${line}`
  console.log(stamped)

  if (logFile) {
    fs.appendFileSync(logFile, `${stamped}\n`)
  }
}

function control(name) {
  if (!/^[a-z]+\.(html|css|js|json)$/.test(name)) {
    return null
  }

  try {
    return fs.readFileSync(path.join(PLUGIN, name), 'utf8').replaceAll('jfbox-', 'jfctl-')
  } catch {
    return null
  }
}

const server = http.createServer((request, response) => {
  log(`HTTP ${request.method} ${request.url} from ${request.socket.remoteAddress}`)
  const match = /^\/control\/([^/?]*)/.exec(request.url ?? '')

  if (match) {
    const name = match[1] || 'index.html'
    const body = control(name)

    if (body !== null) {
      response.writeHead(200, { 'content-type': TYPES[path.extname(name)] ?? 'text/plain' })
      response.end(body)

      return
    }
  }

  response.writeHead(200, { 'access-control-allow-origin': '*', 'content-type': 'text/plain' })
  response.end('listener')
})

server.on('upgrade', (request, socket) => {
  log(`WS ${request.url} from ${socket.remoteAddress}`)
  socket.destroy()
})

net
  .createServer(socket => {
    log(`TURN-TCP connection from ${socket.remoteAddress}:${socket.remotePort}`)
    socket.on('data', chunk => log(`TURN-TCP ${chunk.length} bytes`))
    socket.on('error', () => undefined)
  })
  .listen(47802, HOST)

const udp = dgram.createSocket('udp4')
udp.on('message', (message, from) => log(`STUN-UDP ${message.length} bytes from ${from.address}:${from.port}`))
udp.bind(47803, HOST)

server.listen(47801, HOST, () => log('listening on 47801 (http, ws), 47802 (TURN over TCP), 47803 (STUN over UDP)'))
