import { useEffect, useState } from 'react';
import { ArrowLeft, Download, FileText } from 'lucide-react';
import BrandLogo from '../components/BrandLogo';
import { getAllReports } from '../api';

export default function AllReports({ projects, onBack }) {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    getAllReports()
      .then(data => { if (!cancelled) setReports(Array.isArray(data) ? data : []); })
      .catch(() => { if (!cancelled) setReports([]); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);

  const projectById = Object.fromEntries((projects || []).map(p => [p._id || p.id, p]));
  const items = reports.length > 0
    ? reports.map(r => ({
        key: r._id || r.jobId,
        title: r.title || projectById[r.projectId]?.projectName || 'Inspection Report',
        company: projectById[r.projectId]?.companyName || r.metadata?.companyName || '—',
        location: projectById[r.projectId]?.location || r.metadata?.location || '—',
        date: r.createdAt ? new Date(r.createdAt).toLocaleString() : (projectById[r.projectId]?.date || '—'),
        status: r.status || 'DRAFT_INCOMPLETE',
        findingCount: r.findingCount ?? (r.findings?.length || 0),
        raw: r,
      }))
    : (projects || []).filter(p => p.status === 'Completed').map(p => ({
        key: p._id || p.id,
        title: p.projectName,
        company: p.companyName,
        location: p.location,
        date: p.date || '—',
        status: p.status,
        findingCount: p.totalDefects ?? 0,
        raw: p,
      }));

  const exportJsonReport = (item) => {
    const blob = new Blob([JSON.stringify(item.raw, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${(item.title || 'solar-report').replaceAll(/[^a-z0-9-_]+/gi, '_')}.json`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div style={s.page}>
      <div style={s.topbar}>
        <div style={s.logo}><BrandLogo /></div>
        <button style={s.btnBack} onClick={onBack}><ArrowLeft size={13} /> Back to Projects</button>
      </div>

      <div style={s.content}>
        <div style={s.heading}>All Reports</div>
        <div style={s.sub}>Saved inspection reports from analyzed solar projects (severity status remains unvalidated without field sign-off)</div>

        {loading ? (
          <div style={s.empty}>Loading saved reports...</div>
        ) : items.length === 0 ? (
          <div style={s.empty}>
            <FileText size={48} color="#334155" />
            <div style={{ marginTop: 12, color: '#64748b', fontSize: 14 }}>No saved reports yet.</div>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
            {items.map((item, i) => (
              <div key={item.key || i} style={s.reportCard}>
                <div style={s.reportLeft}>
                  <div style={s.reportNum}>{i + 1}</div>
                  <div>
                    <div style={s.reportName}>{item.title}</div>
                    <div style={s.reportMeta}>
                      {item.company} · {item.location} · {item.date} · {item.findingCount} finding{item.findingCount === 1 ? '' : 's'}
                    </div>
                  </div>
                </div>
                <div style={s.reportRight}>
                  <span style={item.status === 'COMPLETED' || item.status === 'Completed' ? s.badgeGreen : s.badgeAmber}>
                    {item.status}
                  </span>
                  <button style={s.btnPdf} onClick={() => window.print()}><Download size={12} /> Print / PDF</button>
                  <button style={s.btnWord} onClick={() => exportJsonReport(item)}><FileText size={12} /> JSON</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

const s = {
  page: { minHeight: '100vh', background: '#ffffff', color: '#0a2545', fontFamily: "'Segoe UI',sans-serif", display: 'flex', flexDirection: 'column' },
  topbar: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '14px 32px', background: '#ffffff', borderBottom: '1px solid #d9e2f0' },
  logo: { display: 'flex', alignItems: 'center', gap: 8 },
  btnBack: { display: 'inline-flex', alignItems: 'center', gap: 6, padding: '7px 14px', background: 'transparent', color: '#0a2545', border: '1px solid #d9e2f0', borderRadius: 7, fontSize: 13, cursor: 'pointer' },
  content: { flex: 1, padding: '36px 48px', background: '#ffffff' },
  heading: { fontSize: 24, fontWeight: 700, marginBottom: 4, color: '#0a2545' },
  sub: { fontSize: 13, color: '#55657f', marginBottom: 28 },
  empty: { display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '80px 0', color: '#55657f' },
  reportCard: { background: '#ffffff', border: '1px solid #d9e2f0', borderRadius: 10, padding: '16px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', boxShadow: '0 2px 8px rgba(10,37,69,0.04)' },
  reportLeft: { display: 'flex', alignItems: 'center', gap: 16 },
  reportNum: { width: 32, height: 32, borderRadius: '50%', background: '#0a2545', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13, fontWeight: 700, color: '#fff', flexShrink: 0 },
  reportName: { fontSize: 15, fontWeight: 600, color: '#0a2545', marginBottom: 3 },
  reportMeta: { fontSize: 12, color: '#55657f' },
  reportRight: { display: 'flex', alignItems: 'center', gap: 10 },
  badgeGreen: { display: 'inline-block', padding: '3px 10px', borderRadius: 20, fontSize: 11, fontWeight: 600, background: '#eefdf5', color: '#0a2545', border: '1px solid #b7d7c7' },
  badgeAmber: { display: 'inline-block', padding: '3px 10px', borderRadius: 20, fontSize: 11, fontWeight: 600, background: '#fef3c7', color: '#92400e', border: '1px solid #fcd34d' },
  btnPdf:  { display: 'inline-flex', alignItems: 'center', gap: 5, padding: '6px 14px', background: '#b91c1c', color: '#fff', border: 'none', borderRadius: 6, fontSize: 12, cursor: 'pointer' },
  btnWord: { display: 'inline-flex', alignItems: 'center', gap: 5, padding: '6px 14px', background: '#0a2545', color: '#fff', border: 'none', borderRadius: 6, fontSize: 12, cursor: 'pointer' },
};
