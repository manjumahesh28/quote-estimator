import { Fragment, useEffect, useState } from 'react'
import { api } from './api.js'
import BackgroundArt from './BackgroundArt.jsx'

const TIERS = ['', 'Economy', 'Standard', 'Premium', 'Luxury']

const money = (n, dp = 0) =>
  n === null || n === undefined || n === ''
    ? '—'
    : Number(n).toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp })

function useMeta() {
  const [meta, setMeta] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    api.meta().then(setMeta).catch((e) => setError(e.message))
  }, [])
  return { meta, error }
}

export default function App() {
  const [tab, setTab] = useState('estimate')
  const tabs = [
    ['estimate', 'New estimate'],
    ['quotations', 'Past quotations'],
    ['history', 'History'],
  ]
  return (
    <div className="app">
    <BackgroundArt />
      <header className="top">
        <div>
          <h1>Quote Estimator</h1>
          <p className="muted">Estimate a new project from the closest past quotations</p>
        </div>
        <nav className="tabs">
          {tabs.map(([key, label]) => (
            <button key={key} className={tab === key ? 'tab active' : 'tab'} onClick={() => setTab(key)}>
              {label}
            </button>
          ))}
        </nav>
      </header>
      <main>
        {tab === 'estimate' && <EstimateTab />}
        {tab === 'quotations' && <QuotationsTab />}
        {tab === 'history' && <HistoryTab />}
      </main>
    </div>
  )
}

// ---------- New estimate ----------

const DEFAULTS = {
  project_name: '',
  building_type: 'villa',
  location: 'Dubai',
  area_sqm: 650,
  floors: 2,
  quality_tier: 3,
}

function EstimateTab() {
  const { meta, error: metaError } = useMeta()
  const [form, setForm] = useState(DEFAULTS)
  const [save, setSave] = useState(true)
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }))

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const data = await api.estimate({
        ...form,
        area_sqm: Number(form.area_sqm),
        floors: Number(form.floors),
        quality_tier: Number(form.quality_tier),
        save,
      })
      setResult(data)
    } catch (err) {
      setResult(null)
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section>
      <form className="panel form" onSubmit={submit}>
        <label className="wide">
          Project name
          <input value={form.project_name} onChange={set('project_name')} required placeholder="e.g. Al Barsha Villa" />
        </label>
        <label>
          Building type
          <select value={form.building_type} onChange={set('building_type')}>
            {(meta?.building_types || []).map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </label>
        <label>
          Location
          <select value={form.location} onChange={set('location')}>
            {(meta?.locations || []).map((l) => (
              <option key={l.value} value={l.value}>{l.label}</option>
            ))}
          </select>
        </label>
        <label>
          Area (m²)
          <input type="number" min="1" step="any" value={form.area_sqm} onChange={set('area_sqm')} required />
        </label>
        <label>
          Floors
          <input type="number" min="1" value={form.floors} onChange={set('floors')} required />
        </label>
        <label>
          Quality
          <select value={form.quality_tier} onChange={set('quality_tier')}>
            {(meta?.quality_tiers || []).map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </label>
        <label className="check">
          <input type="checkbox" checked={save} onChange={(e) => setSave(e.target.checked)} />
          Save this estimate to history
        </label>
        <div className="actions wide">
          <button className="primary" disabled={busy || !meta}>{busy ? 'Estimating…' : 'Estimate'}</button>
        </div>
      </form>

      {(error || metaError) && <div className="error">{error || metaError}</div>}
      {result && <Result data={result} />}
    </section>
  )
}

function Card({ label, value, strong }) {
  return (
    <div className={strong ? 'card strong' : 'card'}>
      <div className="card-label">{label}</div>
      <div className="card-value">{value}</div>
    </div>
  )
}

function Result({ data }) {
  const r = data.result
  return (
    <div className="result">
      <div className="cards">
        <Card label="Estimated cost (AED)" value={money(r.estimated_cost)} strong />
        <Card label="Range (AED)" value={`${money(r.low_cost)} – ${money(r.high_cost)}`} />
        <Card label="Rate per m² (AED)" value={money(r.rate_per_sqm)} />
        <Card label="VAT (AED)" value={money(r.vat)} />
        <Card label="Total incl. VAT (AED)" value={money(r.total_with_vat)} strong />
        <Card label="Confidence" value={r.confidence} />
      </div>

      {r.warnings.map((w) => (
        <div className="warning" key={w}>{w}</div>
      ))}

      <h2>Closest past quotations</h2>
      <p className="muted">
        {r.matches.length} of {r.candidates_considered} considered. Rates are adjusted for time,
        quality and location; closer matches carry more weight.
      </p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Reference</th><th>Project</th><th>Type</th><th>Location</th><th>Year</th>
              <th>Quality</th><th className="num">Similarity</th><th className="num">Original AED/m²</th>
              <th className="num">Adjusted AED/m²</th><th className="num">Weight</th>
            </tr>
          </thead>
          <tbody>
            {r.matches.map((m) => (
              <tr key={m.reference}>
                <td>{m.reference}</td>
                <td>{m.project_name}</td>
                <td>{m.building_type.replaceAll('_', ' ')}</td>
                <td>{m.location}</td>
                <td>{m.quote_year}</td>
                <td>{TIERS[m.quality_tier]}</td>
                <td className="num">{m.similarity}%</td>
                <td className="num">{money(m.original_rate, 2)}</td>
                <td className="num">{money(m.adjusted_rate, 2)}</td>
                <td className="num">{Math.round(m.weight * 100)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>Bill of quantities</h2>
      <BoqTable boq={r.boq} net={r.estimated_cost} vat={r.vat} total={r.total_with_vat} />
    </div>
  )
}

function BoqTable({ boq, net, vat, total }) {
  const [open, setOpen] = useState(() => Object.fromEntries(boq.map((c) => [c.number, true])))
  const toggle = (n) => setOpen((o) => ({ ...o, [n]: !o[n] }))

  function downloadCsv() {
    const header = ['Code', 'Category', 'Item', 'Description', 'Unit', 'Quantity', 'Rate (AED)', 'Amount (AED)']
    const rows = boq.flatMap((cat) =>
      cat.items.map((it) => [it.code, cat.title, it.item, it.description, it.unit,
        it.quantity ?? '', it.rate ?? '', it.amount]),
    )
    const csv = [header, ...rows]
      .map((row) => row.map((v) => `"${String(v).replaceAll('"', '""')}"`).join(','))
      .join('\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
    const a = document.createElement('a')
    a.href = url
    a.download = 'bill-of-quantities.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div>
      <div className="toolbar">
        <button onClick={downloadCsv}>Download CSV</button>
        <span className="muted">Lump-sum items show unit “LS” and no quantity.</span>
      </div>
      <div className="table-wrap">
        <table className="boq">
          <thead>
            <tr>
              <th>Code</th><th>Item</th><th>Description</th><th>Unit</th>
              <th className="num">Quantity</th><th className="num">Rate (AED)</th><th className="num">Amount (AED)</th>
            </tr>
          </thead>
          <tbody>
            {boq.map((cat) => (
              <Fragment key={cat.number}>
                <tr className="boq-cat" onClick={() => toggle(cat.number)}>
                  <td colSpan={6}>
                    {open[cat.number] ? '▾' : '▸'} {cat.number}. {cat.title}
                    <span className="muted"> · {cat.percent}%</span>
                  </td>
                  <td className="num">{money(cat.subtotal)}</td>
                </tr>
                {open[cat.number] && cat.items.map((it) => (
                  <tr key={it.code} className="boq-line">
                    <td>{it.code}</td>
                    <td>{it.item}</td>
                    <td className="muted">{it.description}</td>
                    <td>{it.unit}</td>
                    <td className="num">{money(it.quantity, 2)}</td>
                    <td className="num">{money(it.rate, 2)}</td>
                    <td className="num">{money(it.amount)}</td>
                  </tr>
                ))}
              </Fragment>
            ))}
            <tr className="boq-total">
              <td colSpan={6}>Estimated cost (net)</td>
              <td className="num">{money(net)}</td>
            </tr>
            <tr className="boq-total">
              <td colSpan={6}>VAT</td>
              <td className="num">{money(vat)}</td>
            </tr>
            <tr className="boq-total strong">
              <td colSpan={6}>Total incl. VAT</td>
              <td className="num">{money(total)}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}

// ---------- Past quotations ----------

function QuotationsTab() {
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [openId, setOpenId] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const load = () =>
    api.quotations()
      .then((d) => setRows(d.results))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))

  useEffect(() => { load() }, [])

  async function upload(e) {
    const file = e.target.files[0]
    e.target.value = ''
    if (!file) return
    setError('')
    try {
      const r = await api.uploadQuotations(file)
      const shown = r.problems.slice(0, 5).join('\n')
      setMessage(`Created ${r.created}, updated ${r.updated}.` + (shown ? `\n${shown}` : ''))
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  async function remove(q) {
    if (!window.confirm(`Delete ${q.reference} (${q.project_name})?`)) return
    try {
      await api.deleteQuotation(q.id)
      load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <section>
      <div className="panel toolbar">
        <label className="file-button">
          Upload CSV
          <input type="file" accept=".csv,text/csv" onChange={upload} hidden />
        </label>
        <span className="muted">One row per BOQ line, grouped by reference. See the README for the columns.</span>
      </div>
      {message && <div className="warning pre">{message}</div>}
      {error && <div className="error">{error}</div>}
      {loading ? <p className="muted">Loading…</p> : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Reference</th><th>Project</th><th>Type</th><th>Location</th><th className="num">Area</th>
                <th>Quality</th><th>Year</th><th className="num">Total (AED)</th><th className="num">BOQ lines</th><th></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((q) => (
                <Fragment key={q.id}>
                  <tr>
                    <td>{q.reference}</td>
                    <td>{q.project_name}</td>
                    <td>{q.building_type.replaceAll('_', ' ')}</td>
                    <td>{q.location}</td>
                    <td className="num">{money(q.area_sqm)} m²</td>
                    <td>{TIERS[q.quality_tier]}</td>
                    <td>{q.quote_year}</td>
                    <td className="num">{money(q.total_cost)}</td>
                    <td className="num">{q.items.length}</td>
                    <td className="actions">
                      <button onClick={() => setOpenId(openId === q.id ? null : q.id)}>
                        {openId === q.id ? 'Hide BOQ' : 'View BOQ'}
                      </button>
                      <button className="danger" onClick={() => remove(q)}>Delete</button>
                    </td>
                  </tr>
                  {openId === q.id && (
                    <tr>
                      <td colSpan={10}>
                        <table className="boq">
                          <thead>
                            <tr><th>Category</th><th>Item</th><th>Unit</th><th className="num">Quantity</th><th className="num">Rate</th><th className="num">Amount (AED)</th></tr>
                          </thead>
                          <tbody>
                            {q.items.map((it) => (
                              <tr key={it.id}>
                              <td>{it.category.replaceAll('_', ' ')}</td>
                                <td>{it.item}</td>
                                <td>{it.unit}</td>
                                <td className="num">{money(it.quantity, 2)}</td>
                                <td className="num">{money(it.rate, 2)}</td>
                                <td className="num">{money(it.amount)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

// ---------- History ----------

function HistoryTab() {
  const [rows, setRows] = useState([])
  const [error, setError] = useState('')
  useEffect(() => {
    api.estimates().then((d) => setRows(d.results)).catch((e) => setError(e.message))
  }, [])
  return (
    <section>
      {error && <div className="error">{error}</div>}
      {rows.length === 0 && !error && <p className="muted">No saved estimates yet.</p>}
      {rows.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th><th>Project</th><th>Type</th><th>Location</th><th className="num">Area</th>
                <th className="num">Estimate (AED)</th><th className="num">Incl. VAT (AED)</th><th>Confidence</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((e) => (
                <tr key={e.id}>
                  <td>{new Date(e.created_at).toLocaleString()}</td>
                  <td>{e.project_name}</td>
                  <td>{e.building_type.replaceAll('_', ' ')}</td>
                  <td>{e.location}</td>
                  <td className="num">{money(e.area_sqm)} m²</td>
                  <td className="num">{money(e.estimated_cost)}</td>
                  <td className="num">{money(e.total_with_vat)}</td>
                  <td>{e.confidence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
