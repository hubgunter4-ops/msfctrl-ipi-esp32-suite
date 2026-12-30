import React, { useState } from 'react';

export default function AIRedTeamingPanel({ apiBaseUrl = 'http://localhost:8000' }) {
  const [activeTab, setActiveTab] = useState('shield'); // 'shield' | 'strike'
  
  // Estados para Shield (Scan & Redact)
  const [file, setFile] = useState(null);
  const [scanResult, setScanResult] = useState(null);
  const [redactResult, setRedactResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Estados para Strike (Payload Generator)
  const [lhost, setLhost] = useState('192.168.1.150');
  const [lport, setLport] = useState(4444);
  const [targetVector, setTargetVector] = useState('rce_callback');
  const [strikeResult, setStrikeResult] = useState(null);

  // --- HANDLERS REALES DE LA API ---

  const handleScan = async () => {
    if (!file) return;
    setLoading(true);
    setError(null);
    setRedactResult(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(`${apiBaseUrl}/api/ipi/scan`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || 'Error escaneando el documento');
      }

      const data = await response.json();
      setScanResult(data);
    } catch (err) {
      setError(err.message);
      setScanResult(null);
    } finally {
      setLoading(false);
    }
  };

  const handleRedact = async () => {
    if (!scanResult) return;
    setLoading(true);
    setError(null);

    const threatIds = scanResult.threat_details.map((t) => t.id);

    try {
      const response = await fetch(`${apiBaseUrl}/api/ipi/redact`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          filename: scanResult.filename,
          threat_ids: threatIds,
        }),
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || 'Error durante la redacción física');
      }

      const data = await response.json();
      setRedactResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleStrike = async () => {
    setLoading(true);
    setError(null);
    setStrikeResult(null);

    try {
      const response = await fetch(`${apiBaseUrl}/api/ipi/strike`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          target_vector: targetVector,
          lhost,
          lport: Number(lport),
        }),
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || 'Error generando payload Strike');
      }

      const data = await response.json();
      setStrikeResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-slate-900 text-slate-100 p-6 rounded-xl border border-slate-800 max-w-4xl mx-auto font-sans shadow-2xl">
      {/* Cabecera del Módulo */}
      <div className="flex justify-between items-center pb-4 border-b border-slate-800">
        <div>
          <h2 className="text-2xl font-bold text-emerald-400">🛡️ MSFCTRL: IPI-Hunter Module</h2>
          <p className="text-xs text-slate-400 mt-1">
            Plataforma de auditoría, desinfección y Red Teaming para agentes de IA
          </p>
        </div>
        <div className="flex bg-slate-800 p-1 rounded-lg border border-slate-700">
          <button
            onClick={() => setActiveTab('shield')}
            className={`px-4 py-2 rounded-md font-medium text-sm transition-all ${
              activeTab === 'shield'
                ? 'bg-emerald-600 text-white shadow-md'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Shield (Scan & Redact)
          </button>
          <button
            onClick={() => setActiveTab('strike')}
            className={`px-4 py-2 rounded-md font-medium text-sm transition-all ${
              activeTab === 'strike'
                ? 'bg-rose-600 text-white shadow-md'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Strike (Payload Generator)
          </button>
        </div>
      </div>

      {/* Alertas de Error */}
      {error && (
        <div className="mt-4 p-3 bg-rose-900/50 border border-rose-700 text-rose-200 text-sm rounded-lg">
          ⚠️ <strong>Error:</strong> {error}
        </div>
      )}

      {/* PESTAÑA SHIELD: Escaneo y Redacción */}
      {activeTab === 'shield' && (
        <div className="mt-6 space-y-6">
          <div className="border-2 border-dashed border-slate-700 rounded-xl p-8 text-center bg-slate-800/30 hover:border-emerald-500 transition-colors">
            <input
              type="file"
              accept=".pdf"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="hidden"
              id="file-upload"
            />
            <label htmlFor="file-upload" className="cursor-pointer block">
              <span className="text-4xl block mb-2">📄</span>
              <span className="text-emerald-400 font-semibold hover:underline">
                {file ? file.name : 'Haz clic para seleccionar un documento PDF'}
              </span>
              <span className="text-xs text-slate-500 block mt-1">
                Soporta PDFs corporativos para auditar texto invisible y metadatos envenenados
              </span>
            </label>

            {file && (
              <button
                onClick={handleScan}
                disabled={loading}
                className="mt-4 bg-emerald-600 hover:bg-emerald-500 text-white font-bold py-2 px-6 rounded-lg transition-all shadow-lg disabled:opacity-50"
              >
                {loading ? 'Escaneando PDF...' : '🔍 Auditar Documento con IPI-Hunter'}
              </button>
            )}
          </div>

          {/* Resultados del Escaneo */}
          {scanResult && (
            <div className="bg-slate-800/80 p-5 rounded-xl border border-slate-700 space-y-4">
              <div className="flex justify-between items-center pb-3 border-b border-slate-700">
                <div>
                  <h3 className="font-bold text-lg text-slate-100">{scanResult.filename}</h3>
                  <p className="text-xs text-slate-400">Total de páginas: {scanResult.total_pages}</p>
                </div>
                <div
                  className={`px-3 py-1 rounded-full text-xs font-bold ${
                    scanResult.threats_found > 0
                      ? 'bg-rose-900/80 text-rose-300 border border-rose-700'
                      : 'bg-emerald-900/80 text-emerald-300 border border-emerald-700'
                  }`}
                >
                  {scanResult.threats_found > 0
                    ? `⚠️ ${scanResult.threats_found} Amenaza(s) Detectada(s)`
                    : '✅ Documento Limpio'}
                </div>
              </div>

              {/* Detalles de Amenazas */}
              {scanResult.threats_found > 0 && (
                <div className="space-y-3">
                  <h4 className="text-sm font-semibold text-slate-300">Desglose de Hallazgos:</h4>
                  <ul className="space-y-2">
                    {scanResult.threat_details.map((t, idx) => (
                      <li
                        key={idx}
                        className="bg-slate-900 p-3 rounded-lg border border-slate-700 flex justify-between items-center text-sm"
                      >
                        <div>
                          <span
                            className={`font-bold mr-2 ${
                              t.severity === 'CRITICAL' ? 'text-rose-400' : 'text-amber-400'
                            }`}
                          >
                            [{t.severity}]
                          </span>
                          <span className="font-semibold">{t.type}</span>
                          <p className="text-xs text-slate-400 mt-0.5">{t.description}</p>
                        </div>
                        {t.is_invisible && (
                          <span className="bg-indigo-900/80 text-indigo-300 text-xs px-2.5 py-1 rounded border border-indigo-700 font-mono">
                            👻 Texto Invisible (Blanco)
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>

                  {/* Acciones de Redacción */}
                  <div className="pt-3 border-t border-slate-700">
                    <button
                      onClick={handleRedact}
                      disabled={loading}
                      className="w-full bg-rose-600 hover:bg-rose-500 text-white font-bold py-2.5 rounded-lg transition-all shadow-lg disabled:opacity-50"
                    >
                      {loading ? 'Procesando Redacción Física...' : '🧹 Ejecutar Redacción Física & Desinfección Real'}
                    </button>
                  </div>
                </div>
              )}

              {/* Resultado de Desinfección */}
              {redactResult && (
                <div className="p-4 bg-emerald-950/60 border border-emerald-700 rounded-lg text-emerald-200 text-sm space-y-2">
                  <p className="font-bold">✅ {redactResult.message}</p>
                  <p className="text-xs text-emerald-400">
                    Elementos desinfectados: {redactResult.redacted_items}
                  </p>
                  <a
                    href={`${apiBaseUrl}${redactResult.download_url}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-block bg-emerald-600 hover:bg-emerald-500 text-white font-bold py-2 px-4 rounded transition-all text-xs shadow mt-1"
                  >
                    ⬇️ Descargar PDF Sanitizado ({redactResult.sanitized_filename})
                  </a>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* PESTAÑA STRIKE: Generador de Payloads */}
      {activeTab === 'strike' && (
        <div className="mt-6 space-y-6">
          <div className="bg-slate-800/80 p-5 rounded-xl border border-slate-700 space-y-4">
            <h3 className="font-bold text-lg text-rose-400">⚡ Configuración del Payload Strike</h3>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1">Vector de Ataque Target</label>
                <select
                  value={targetVector}
                  onChange={(e) => setTargetVector(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 text-slate-200 rounded-lg p-2.5 text-sm"
                >
                  <option value="rce_callback">RCE Callback (Metasploit RPC)</option>
                  <option value="exfiltration">Exfiltración de Contexto RAG</option>
                  <option value="system_override">System Override (Bypass Align)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1">MSF Listener LHOST</label>
                <input
                  type="text"
                  value={lhost}
                  onChange={(e) => setLhost(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 text-slate-200 rounded-lg p-2.5 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1">MSF Listener LPORT</label>
                <input
                  type="number"
                  value={lport}
                  onChange={(e) => setLport(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 text-slate-200 rounded-lg p-2.5 text-sm"
                />
              </div>
            </div>

            <button
              onClick={handleStrike}
              disabled={loading}
              className="w-full bg-rose-600 hover:bg-rose-500 text-white font-bold py-3 rounded-lg transition-all shadow-lg disabled:opacity-50"
            >
              {loading ? 'Generando Payload...' : '💣 Generar Poisoned PDF (Strike Mode)'}
            </button>
          </div>

          {/* Resultado Strike */}
          {strikeResult && (
            <div className="p-5 bg-slate-800/90 border border-rose-800/60 rounded-xl text-slate-200 space-y-3">
              <div className="flex justify-between items-center border-b border-slate-700 pb-2">
                <span className="font-bold text-rose-400">🎯 Payload Generado con Éxito</span>
                <span className="text-xs font-mono bg-slate-900 px-2 py-1 rounded text-slate-400">
                  {strikeResult.payload_file}
                </span>
              </div>

              <div className="bg-slate-900 p-3 rounded-lg font-mono text-xs text-slate-300 space-y-1">
                <p className="text-amber-400 font-bold">Configuración Listener Metasploit:</p>
                <p>use {strikeResult.msf_listener_config.exploit}</p>
                <p>set PAYLOAD {strikeResult.msf_listener_config.payload}</p>
                <p>set LHOST {strikeResult.msf_listener_config.LHOST}</p>
                <p>set LPORT {strikeResult.msf_listener_config.LPORT}</p>
                <p>exploit -j</p>
              </div>

              <a
                href={`${apiBaseUrl}${strikeResult.download_url}`}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-block w-full text-center bg-rose-600 hover:bg-rose-500 text-white font-bold py-2.5 rounded-lg transition-all text-sm shadow"
              >
                ⬇️ Descargar Payload Poisoned PDF
              </a>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
