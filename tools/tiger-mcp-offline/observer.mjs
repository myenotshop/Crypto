// Offline simulation contract for one instrument. No network, MCP client or trade methods.
const integer = Number.isSafeInteger
const nat = x => integer(x) && x >= 0
const name = s => typeof s === 'string' && s.trim() !== '' && s === s.trim()
const record = x => x !== null && typeof x === 'object' && !Array.isArray(x)
const unknown = reason => ({state:'UNKNOWN', reason, lots:null, stop:'UNKNOWN'})
const identity = ['connection','account','market','symbol','session']
const streams = ['positions','orders','conditional']

export function observer(scope, maxAgeMs) {
  if (!record(scope) || !identity.every(k => name(scope[k])) || !nat(maxAgeMs) || !maxAgeMs)
    throw new TypeError('Invalid scope or model age limit')
  const expected = {...scope}
  let high = -1, lastTime = -1, lastObserved = -1, revoked = false
  const belongs = x => record(x) && identity.every(k => x[k] === expected[k])

  return function observe(x, now) {
    if (revoked) return unknown('SESSION_ENDED')
    if (!belongs(x) || x.mode !== 'VIEW' || x.tradingEnabled !== false || x.online !== true) {
      revoked = true
      return unknown('ACCESS_OR_CONNECTION')
    }
    if (!nat(now) || now < lastTime || !nat(x.seq)) {
      revoked = true
      return unknown('CLOCK_OR_SEQUENCE')
    }
    lastTime = now
    if (x.seq <= high) return unknown('REPLAY')
    high = x.seq
    if (!nat(x.at) || x.at < lastObserved || x.at > now || now-x.at > maxAgeMs)
      return unknown('TIMESTAMP')
    lastObserved = x.at
    if (!streams.every(k => belongs(x[k]) && x[k].seq === x.seq &&
        x[k].at === x.at && x[k].complete === true)) return unknown('INCOMPLETE')
    // Signed integer lots. Two hedge legs must never be netted to zero.
    const {lots, oneWay} = x.positions
    if (oneWay !== true || !integer(lots)) return unknown('POSITION')
    const ids = new Set()
    let stopLots = 0, stops = 0
    for (const stream of ['orders','conditional']) {
      if (!Array.isArray(x[stream].live)) return unknown('ORDERS')
      for (const o of x[stream].live) {
        if (!record(o) || !name(o.id) || ids.has(o.id) || !nat(o.left) || o.left === 0 ||
            !['BUY','SELL'].includes(o.side) || !['ACTIVE','CANCEL_PENDING'].includes(o.status) ||
            !['LIMIT','STOP','TARGET'].includes(o.kind) || typeof o.reduceOnly !== 'boolean')
          return unknown('ORDER_DETAIL')
        ids.add(o.id)
        if (o.kind === 'STOP') {
          stops++
          if (o.status === 'ACTIVE' && o.reduceOnly && o.side === (lots>0?'SELL':'BUY'))
            stopLots = o.left
        }
      }
    }
    if (lots === 0)
      return {state:ids.size?'RESIDUAL':'FLAT', lots, live:ids.size, stop:'N/A'}
    // Quantity comparison only. No inference about trigger price or execution.
    const stop = stops>1 ? 'AMBIGUOUS' : stopLots===0 ? 'UNVERIFIED' :
      stopLots<Math.abs(lots) ? 'SHORT' : stopLots>Math.abs(lots) ? 'EXCESS' : 'MATCH'
    return {state:'OPEN', lots, live:ids.size, stop}
  }
}
