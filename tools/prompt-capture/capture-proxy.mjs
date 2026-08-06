// capture-proxy.mjs — mechanical system-prompt capture for Claude Code.
//
// WHY THIS EXISTS
// An agent's rendering of its own system prompt is unreliable (quill-works ATTRIBUTION.md: 002's agent
// described its own prompt wrongly; every "verbatim" paste is a lead, not ground truth). This proxy captures
// what the CLI actually SENDS to the API, which is the composed system prompt itself — no cooperation from the
// model, not declinable, byte-exact.
//
// HOW
// Claude Code → http://localhost:PORT (plain HTTP, set via ANTHROPIC_BASE_URL) → this proxy →
// https://api.anthropic.com (HTTPS, headers forwarded verbatim including auth). The client→proxy hop is plain
// localhost HTTP, so there is NO TLS interception and no certificate to install. We log the `system` field of
// every /v1/messages request, then forward untouched and stream the response back.
//
// The capture happens BEFORE the upstream forward, so a capture file is written even if the network is down.

import http from 'node:http'
import https from 'node:https'
import { writeFileSync, mkdirSync } from 'node:fs'
import { resolve } from 'node:path'

const LISTEN_PORT = Number(process.env.CAPTURE_PORT ?? 8788)
const UPSTREAM_HOST = 'api.anthropic.com'
const UPSTREAM_PORT = 443
const OUTPUT_DIRECTORY = resolve(process.env.CAPTURE_OUT ?? './captures/')
const MESSAGES_PATH_FRAGMENT = '/v1/messages'
const HTTP_BAD_GATEWAY = 502

// The composed system prompt begins with a telemetry line the harness prepends, e.g.
//   x-anthropic-billing-header: cc_version=2.1.220.ef5; cc_entrypoint=cli;
// That is metadata, not prompt. We strip it from the captured .txt ("just the prompt") but parse its
// cc_version / cc_entrypoint into the record, because those two fields ARE the attribution — losing them
// would make a capture unversioned (the exact gap quill-works ATTRIBUTION.md exists to close).
const BILLING_HEADER_PREFIX = 'x-anthropic-billing-header:'

mkdirSync(OUTPUT_DIRECTORY, { recursive: true })

let requestCounter = 0

// The `system` field is either a plain string or an array of content blocks (each possibly carrying
// cache_control). Flatten both shapes to raw text so two captures diff cleanly.
function systemFieldToText(systemField) {
  if (typeof systemField === 'string') {
    return systemField
  }
  if (Array.isArray(systemField)) {
    return systemField
      .map(block => (typeof block === 'string' ? block : (block?.text ?? '')))
      .join('\n')
  }
  return ''
}

// Separate the leading billing-header line (metadata) from the prompt body, and pull cc_version /
// cc_entrypoint out of it for the record. Returns the header fields plus the header-stripped prompt.
// If no billing header is present (older harness, or a non-main request), the prompt passes through whole.
function splitBillingHeader(systemText) {
  const firstLineEnd = systemText.indexOf('\n')
  const firstLine = firstLineEnd === -1 ? systemText : systemText.slice(0, firstLineEnd)
  if (!firstLine.startsWith(BILLING_HEADER_PREFIX)) {
    return { ccVersion: null, ccEntrypoint: null, promptText: systemText }
  }
  const ccVersionMatch = firstLine.match(/cc_version=([^;\s]+)/)
  const ccEntrypointMatch = firstLine.match(/cc_entrypoint=([^;\s]+)/)
  const promptText = firstLineEnd === -1 ? '' : systemText.slice(firstLineEnd + 1)
  return {
    ccVersion: ccVersionMatch ? ccVersionMatch[1] : null,
    ccEntrypoint: ccEntrypointMatch ? ccEntrypointMatch[1] : null,
    promptText,
  }
}

function captureRequestBody(requestBody) {
  let parsed
  try {
    parsed = JSON.parse(requestBody.toString('utf8'))
  } catch (parseError) {
    process.stderr.write(`capture: skipped a body that was not JSON (${parseError.message})\n`)
    return
  }

  requestCounter += 1
  const model = parsed.model ?? 'unknown-model'
  const sequence = String(requestCounter).padStart(3, '0')
  const systemText = systemFieldToText(parsed.system)

  const MODEL_OUTPUT_DIRECTORY = `${OUTPUT_DIRECTORY}/${model}`
  mkdirSync(MODEL_OUTPUT_DIRECTORY, { recursive: true })

  // Strip the billing-header metadata line; keep cc_version / cc_entrypoint for the record.
  const { ccVersion, ccEntrypoint, promptText } = splitBillingHeader(systemText)

  // Just the prompt — the header-stripped system text is the artifact you diff between models/versions.
  writeFileSync(resolve(MODEL_OUTPUT_DIRECTORY, `system-${sequence}-${model}.txt`), promptText)

  // Structured sidecar — attribution (cc_version/entrypoint), model, tool names, and block structure.
  const record = {
    capturedAt: new Date().toISOString(),
    model,
    ccVersion,
    ccEntrypoint,
    endpoint: parsed.system === undefined ? 'no-system-field' : MESSAGES_PATH_FRAGMENT,
    systemBlockCount: Array.isArray(parsed.system) ? parsed.system.length : (typeof parsed.system === 'string' ? 1 : 0),
    promptByteLength: Buffer.byteLength(promptText, 'utf8'),
    toolNames: Array.isArray(parsed.tools) ? parsed.tools.map(tool => tool?.name ?? '(unnamed)') : null,
  }
  writeFileSync(resolve(MODEL_OUTPUT_DIRECTORY, `record-${sequence}-${model}.json`), JSON.stringify(record, null, 2))

  process.stderr.write(
    `capture: request ${sequence} model=${model} v=${ccVersion ?? '?'} ep=${ccEntrypoint ?? '?'} promptBytes=${record.promptByteLength} tools=${record.toolNames?.length ?? 0}\n`,
  )
}

const server = http.createServer((clientRequest, clientResponse) => {
  const bodyChunks = []
  clientRequest.on('data', chunk => bodyChunks.push(chunk))
  clientRequest.on('end', () => {
    const requestBody = Buffer.concat(bodyChunks)

    if (clientRequest.url?.includes(MESSAGES_PATH_FRAGMENT) && requestBody.length > 0) {
      captureRequestBody(requestBody)
    }

    // Forward verbatim to the real API. The Host header must name the upstream for TLS routing; every other
    // header (including auth) is passed through unchanged so the CLI's own credentials do the talking.
    const forwardedHeaders = { ...clientRequest.headers, host: UPSTREAM_HOST }
    const upstreamRequest = https.request(
      { host: UPSTREAM_HOST, port: UPSTREAM_PORT, method: clientRequest.method, path: clientRequest.url, headers: forwardedHeaders },
      upstreamResponse => {
        clientResponse.writeHead(upstreamResponse.statusCode ?? HTTP_BAD_GATEWAY, upstreamResponse.headers)
        upstreamResponse.pipe(clientResponse)
      },
    )
    upstreamRequest.on('error', upstreamError => {
      process.stderr.write(`capture: upstream error (${upstreamError.message})\n`)
      if (!clientResponse.headersSent) {
        clientResponse.writeHead(HTTP_BAD_GATEWAY)
      }
      clientResponse.end('capture-proxy: upstream error')
    })
    if (requestBody.length > 0) {
      upstreamRequest.write(requestBody)
    }
    upstreamRequest.end()
  })
})

server.listen(LISTEN_PORT, () => {
  process.stderr.write(
    `capture: proxy on http://localhost:${LISTEN_PORT} -> https://${UPSTREAM_HOST}, writing to ${OUTPUT_DIRECTORY}\n`,
  )
})
