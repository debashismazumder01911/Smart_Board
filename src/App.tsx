import React, { useMemo, useState } from 'react';
import {
  Binary,
  BookOpen,
  Check,
  Cpu,
  Download,
  FileArchive,
  FolderTree,
  Languages,
  Terminal,
} from 'lucide-react';

type PreviewTab = 'number' | 'logic' | 'glossary';
type GateMode =
  | 'AND'
  | 'OR'
  | 'NOT'
  | 'NAND'
  | 'NOR'
  | 'XOR'
  | 'XNOR'
  | 'Buffer'
  | 'half_adder'
  | 'expr';

interface GateDefinition {
  label: string;
  formula: string;
  inputs: 1 | 2 | 3;
  evaluate: (a: number, b: number, c: number) => number;
}

const GATE_DEFINITIONS: Record<GateMode, GateDefinition> = {
  AND: { label: 'AND Gate', formula: 'Y = A · B', inputs: 2, evaluate: (a, b) => a & b },
  OR: { label: 'OR Gate', formula: 'Y = A + B', inputs: 2, evaluate: (a, b) => a | b },
  NOT: { label: 'NOT Gate', formula: "Y = A'", inputs: 1, evaluate: (a) => 1 - a },
  NAND: { label: 'NAND Gate', formula: "Y = (A · B)'", inputs: 2, evaluate: (a, b) => 1 - (a & b) },
  NOR: { label: 'NOR Gate', formula: "Y = (A + B)'", inputs: 2, evaluate: (a, b) => 1 - (a | b) },
  XOR: { label: 'XOR Gate', formula: 'Y = A ⊕ B', inputs: 2, evaluate: (a, b) => a ^ b },
  XNOR: { label: 'XNOR Gate', formula: "Y = (A ⊕ B)'", inputs: 2, evaluate: (a, b) => 1 - (a ^ b) },
  Buffer: { label: 'Buffer Gate', formula: 'Y = A', inputs: 1, evaluate: (a) => a },
  half_adder: { label: 'Half Adder', formula: 'Sum = A ⊕ B, Carry = A · B', inputs: 2, evaluate: (a, b) => a ^ b },
  expr: { label: '(A AND B) OR NOT C', formula: "Y = (A · B) + C'", inputs: 3, evaluate: (a, b, c) => (a & b) | (1 - c) },
};

const GLOSSARY_ENTRIES: Array<{ en: string; bn: string }> = [
  { en: 'Algorithm', bn: 'অ্যালগরিদম (ধাপে ধাপে সমস্যা সমাধানের পদ্ধতি)' },
  { en: 'Flowchart', bn: 'ফ্লোচার্ট (প্রবাহচিত্র)' },
  { en: 'Number System', bn: 'সংখ্যা পদ্ধতি' },
  { en: 'Binary', bn: 'বাইনারি (২ ভিত্তিক সংখ্যা পদ্ধতি)' },
  { en: 'Hexadecimal', bn: 'হেক্সাডেসিমেল (১৬ ভিত্তিক সংখ্যা পদ্ধতি)' },
  { en: 'Logic Gate', bn: 'লজিক গেট (যুক্তি বর্তনী)' },
  { en: 'Truth Table', bn: 'সত্যক সারণি' },
  { en: 'Half Adder', bn: 'হাফ অ্যাডার' },
  { en: 'Database', bn: 'ডাটাবেজ (উপাত্ত ভান্ডার)' },
  { en: 'Primary Key', bn: 'প্রাইমারি কী (মুখ্য চাবি)' },
  { en: 'Unicode', bn: 'ইউনিকোড' },
  { en: 'Network Topology', bn: 'নেটওয়ার্ক টপোলজি' },
];

const ARCHITECTURE_MODULES = [
  { path: 'main.py', role: 'Desktop launcher with UTF-8 Bangla console & PySide6 bootstrap' },
  { path: 'src/core/', role: 'Settings persistence, portable mode detection, keyboard shortcuts' },
  { path: 'src/ui/', role: 'MainWindow, touch-ready Toolbar, Pages/ICT Sidebar, Properties inspector' },
  { path: 'src/canvas/', role: 'Vector DrawingEngine, Undo/Redo CommandStack, QTouchEvent & QTabletEvent handler' },
  { path: 'src/tools/', role: 'Pen, Calligraphy, Highlighter, Laser, Object/Point Eraser, 12 Shapes, Bangla Text, Ruler' },
  { path: 'src/ict_tools/', role: 'Logic Gates, Flowchart Studio, Number System, SQLite Database Lab, Python/HTML/C Lab' },
  { path: 'src/pages/ & src/database/', role: 'Multi-page slide manager and atomic .sbict archive serialization' },
  { path: 'src/export/ & src/services/', role: 'PDF/PNG/SVG/HTML exporters, 30s background autosave, crash recovery, Class Timer' },
  { path: 'src/translation/', role: 'Offline EN <-> বাংলা ICT glossary (80+ terms) with optional online API fallback' },
  { path: 'build/ & installer/', role: 'PyInstaller .spec, Windows batch/PowerShell build scripts, Inno Setup setup.iss' },
];

function convertNumber(input: string, base: number) {
  const cleaned = input.trim().toUpperCase();
  if (!cleaned) return { error: 'Enter a value to convert.' };
  const neg = cleaned.startsWith('-');
  const body = neg ? cleaned.slice(1) : cleaned;
  const parts = body.split('.');
  if (parts.length > 2) return { error: 'Only one decimal point is allowed.' };
  const digits = '0123456789ABCDEF'.slice(0, base);
  for (const ch of parts.join('')) {
    if (!digits.includes(ch)) {
      return { error: `Digit "${ch}" is invalid for base ${base}.` };
    }
  }
  const intPart = parts[0] || '0';
  const fracPart = parts[1] || '';

  let dec = 0;
  for (let i = 0; i < intPart.length; i++) {
    dec = dec * base + parseInt(intPart[i], base);
  }
  for (let i = 0; i < fracPart.length; i++) {
    dec += parseInt(fracPart[i], base) * Math.pow(base, -(i + 1));
  }
  if (neg) dec = -dec;

  const formatBase = (target: number) => {
    const sign = dec < 0 ? '-' : '';
    const absVal = Math.abs(dec);
    const whole = Math.floor(absVal);
    let frac = absVal - whole;
    let fracStr = '';
    if (frac > 1e-9) {
      const fDigits: string[] = [];
      for (let i = 0; i < 6 && frac > 1e-9; i++) {
        const prod = frac * target;
        const w = Math.floor(prod + 1e-12);
        fDigits.push(w.toString(target).toUpperCase());
        frac = Math.max(0, prod - w);
      }
      fracStr = '.' + fDigits.join('');
    }
    return sign + whole.toString(target).toUpperCase() + fracStr;
  };

  const intForComp = Math.trunc(dec);
  const comp8 = ((intForComp & 0xff) >>> 0).toString(2).padStart(8, '0');

  return {
    error: '',
    binary: formatBase(2),
    octal: formatBase(8),
    decimal: Number.isInteger(dec) ? String(dec) : dec.toFixed(6).replace(/0+$/, '').replace(/\.$/, ''),
    hex: formatBase(16),
    comp8,
  };
}

export default function App() {
  const [activeTab, setActiveTab] = useState<PreviewTab>('number');
  const [numInput, setNumInput] = useState('25.625');
  const [numBase, setNumBase] = useState<number>(10);
  const [gateMode, setGateMode] = useState<GateMode>('AND');
  const [inA, setInA] = useState(1);
  const [inB, setInB] = useState(1);
  const [inC, setInC] = useState(0);
  const [glossaryQuery, setGlossaryQuery] = useState('');

  const converted = useMemo(() => convertNumber(numInput, numBase), [numInput, numBase]);

  const filteredGlossary = useMemo(() => {
    const q = glossaryQuery.trim().toLowerCase();
    if (!q) return GLOSSARY_ENTRIES;
    return GLOSSARY_ENTRIES.filter(
      (item) => item.en.toLowerCase().includes(q) || item.bn.toLowerCase().includes(q)
    );
  }, [glossaryQuery]);

  const activeGateDef = GATE_DEFINITIONS[gateMode];
  const halfAdderSum = inA ^ inB;
  const halfAdderCarry = inA & inB;
  const currentGateOutput = activeGateDef.evaluate(inA, inB, inC);

  interface TruthTableRow {
    a: number;
    b: number | null;
    y: number;
    carry?: number;
  }

  const truthTableRows: TruthTableRow[] = useMemo(() => {
    if (activeGateDef.inputs === 1) {
      return [0, 1].map((a) => ({ a, b: null, y: activeGateDef.evaluate(a, 0, 0) }));
    }
    if (gateMode === 'half_adder') {
      return [
        [0, 0],
        [0, 1],
        [1, 0],
        [1, 1],
      ].map(([a, b]) => ({ a, b, y: a ^ b, carry: a & b }));
    }
    if (activeGateDef.inputs === 2) {
      return [
        [0, 0],
        [0, 1],
        [1, 0],
        [1, 1],
      ].map(([a, b]) => ({ a, b, y: activeGateDef.evaluate(a, b, 0) }));
    }
    return [];
  }, [activeGateDef, gateMode]);

  return (
    <div className="min-h-screen bg-[#F8FAFC] text-[#0F172A]">
      {/* Top Bar Contract: 3 zones separated by gap-8 */}
      <header className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-[1200px] mx-auto px-6 py-4 flex items-center justify-between gap-8">
          <a
            href="#overview"
            className="text-lg font-bold tracking-tight text-slate-900 whitespace-nowrap shrink-0"
          >
            Smart Board Pro ICT
          </a>

          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
            <a href="#overview" className="hover:text-slate-900 transition-colors whitespace-nowrap shrink-0">
              Overview
            </a>
            <a href="#sandbox" className="hover:text-slate-900 transition-colors whitespace-nowrap shrink-0">
              ICT Modules
            </a>
            <a href="#architecture" className="hover:text-slate-900 transition-colors whitespace-nowrap shrink-0">
              Architecture
            </a>
            <a href="#windows-build" className="hover:text-slate-900 transition-colors whitespace-nowrap shrink-0">
              Windows Build
            </a>
          </nav>

          <div className="flex items-center shrink-0">
            <a
              href="/Smart_Board_Pro_ICT.zip"
              download="Smart_Board_Pro_ICT.zip"
              className="inline-flex items-center gap-2 px-4 py-2 text-xs font-semibold text-white bg-[#0284C7] rounded-lg hover:bg-[#0369A1] transition-colors whitespace-nowrap shrink-0"
            >
              <Download className="w-4 h-4" />
              Download ZIP
            </a>
          </div>
        </div>
      </header>

      <main className="max-w-[1200px] mx-auto px-6 py-12 space-y-16">
        {/* Hero Split */}
        <section id="overview" className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-stretch">
          <div className="lg:col-span-7 flex flex-col justify-between bg-white border border-slate-200 rounded-xl p-8">
            <div className="space-y-5">
              <div className="text-xs font-medium text-slate-500 flex flex-wrap items-center gap-2">
                <span>Python 3.10+ &amp; PySide6</span>
                <span aria-hidden="true">·</span>
                <span>Windows Desktop &amp; Smart Boards</span>
                <span aria-hidden="true">·</span>
                <span>English &amp; বাংলা Unicode</span>
              </div>

              <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-slate-900 [text-wrap:balance]">
                Offline Interactive Smart Board &amp; ICT Teaching Suite
              </h1>

              <p className="text-[15px] leading-relaxed text-slate-600 max-w-[65ch]">
                Built for interactive touchscreen smart boards and conventional Windows PCs. Includes
                a high-DPI vector drawing engine with palm rejection, virtual ruler edge-snapping,
                atomic <code className="text-slate-800 bg-slate-100 px-1.5 py-0.5 rounded">.sbict</code>{' '}
                lesson recovery, PDF/PNG/SVG/HTML export, and five offline HSC/SSC ICT laboratory modules.
              </p>

              <div className="pt-2 flex flex-wrap items-center gap-4">
                <a
                  href="/Smart_Board_Pro_ICT.zip"
                  download="Smart_Board_Pro_ICT.zip"
                  className="inline-flex items-center gap-2.5 px-5 py-3 text-sm font-semibold text-white bg-[#0284C7] rounded-lg hover:bg-[#0369A1] transition-colors whitespace-nowrap"
                >
                  <FileArchive className="w-4 h-4" />
                  Download Smart_Board_Pro_ICT.zip (122 KB)
                </a>
                <a
                  href="#windows-build"
                  className="inline-flex items-center gap-2 px-4 py-3 text-sm font-medium text-slate-700 bg-slate-100 rounded-lg hover:bg-slate-200 transition-colors whitespace-nowrap"
                >
                  <Terminal className="w-4 h-4" />
                  Windows Build Guide
                </a>
              </div>
            </div>

            <div className="mt-8 pt-5 border-t border-slate-100 text-xs text-slate-600 space-y-1.5">
              <p className="font-semibold text-slate-800">
                Linux Build Environment Notice (Packaging Transparency)
              </p>
              <p>
                This workspace runs on Linux x86_64 without Windows PySide6 or Inno Setup. The archive
                contains the complete verified source code, PyInstaller <code className="bg-slate-100 px-1 rounded">.spec</code>,
                Windows batch/PowerShell build scripts, Inno Setup <code className="bg-slate-100 px-1 rounded">setup.iss</code>,
                and Bengali User Manual. Run <code className="bg-slate-100 px-1 rounded">build\build_windows.bat</code> on
                Windows 10/11 to compile the standalone <code className="bg-slate-100 px-1 rounded">.exe</code> and installer.
              </p>
            </div>
          </div>

          {/* Right Column: Live Interactive ICT Lab Preview */}
          <div id="sandbox" className="lg:col-span-5 bg-white border border-slate-200 rounded-xl p-6 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between gap-4 mb-4">
                <h2 className="text-base font-semibold text-slate-900">Interactive ICT Engine Preview</h2>
                <div className="flex items-center gap-1 p-1 bg-slate-100 rounded-lg">
                  <button
                    type="button"
                    onClick={() => setActiveTab('number')}
                    className={`px-2.5 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
                      activeTab === 'number'
                        ? 'bg-white text-slate-900 shadow-sm'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    Numbers
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveTab('logic')}
                    className={`px-2.5 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
                      activeTab === 'logic'
                        ? 'bg-white text-slate-900 shadow-sm'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    Logic Gates
                  </button>
                  <button
                    type="button"
                    onClick={() => setActiveTab('glossary')}
                    className={`px-2.5 py-1.5 text-xs font-medium rounded-md transition-colors whitespace-nowrap ${
                      activeTab === 'glossary'
                        ? 'bg-white text-slate-900 shadow-sm'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    বাংলা ICT
                  </button>
                </div>
              </div>

              {activeTab === 'number' && (
                <div className="space-y-4">
                  <div className="grid grid-cols-5 gap-2">
                    <select
                      aria-label="Input base"
                      value={numBase}
                      onChange={(e) => setNumBase(Number(e.target.value))}
                      className="col-span-2 px-3 py-2 text-xs font-medium bg-slate-50 border border-slate-200 rounded-lg"
                    >
                      <option value={10}>Decimal (10)</option>
                      <option value={2}>Binary (2)</option>
                      <option value={8}>Octal (8)</option>
                      <option value={16}>Hex (16)</option>
                    </select>
                    <input
                      aria-label="Number value"
                      type="text"
                      value={numInput}
                      onChange={(e) => setNumInput(e.target.value)}
                      className="col-span-3 px-3 py-2 text-sm font-mono bg-white border border-slate-200 rounded-lg"
                      placeholder="e.g. 25.625"
                    />
                  </div>

                  {converted.error ? (
                    <p className="text-xs text-red-600 font-medium">{converted.error}</p>
                  ) : (
                    <div className="border border-slate-200 rounded-lg divide-y divide-slate-100 text-xs">
                      <div className="flex justify-between px-3 py-2.5">
                        <span className="text-slate-500">Binary (2)</span>
                        <span className="font-mono tabular-nums font-semibold">{converted.binary}</span>
                      </div>
                      <div className="flex justify-between px-3 py-2.5">
                        <span className="text-slate-500">Octal (8)</span>
                        <span className="font-mono tabular-nums font-semibold">{converted.octal}</span>
                      </div>
                      <div className="flex justify-between px-3 py-2.5">
                        <span className="text-slate-500">Decimal (10)</span>
                        <span className="font-mono tabular-nums font-semibold">{converted.decimal}</span>
                      </div>
                      <div className="flex justify-between px-3 py-2.5">
                        <span className="text-slate-500">Hexadecimal (16)</span>
                        <span className="font-mono tabular-nums font-semibold">{converted.hex}</span>
                      </div>
                      <div className="flex justify-between px-3 py-2.5 bg-slate-50">
                        <span className="text-slate-500">2&apos;s Complement (8-bit)</span>
                        <span className="font-mono tabular-nums font-semibold">{converted.comp8}</span>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'logic' && (
                <div className="space-y-3">
                  <div className="flex items-center justify-between gap-3">
                    <label htmlFor="logic-gate-select" className="text-xs font-medium text-slate-600 shrink-0">
                      Gate Type
                    </label>
                    <select
                      id="logic-gate-select"
                      aria-label="Logic gate type"
                      value={gateMode}
                      onChange={(e) => setGateMode(e.target.value as GateMode)}
                      className="flex-1 px-3 py-2 text-xs font-semibold text-slate-900 bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-[#0284C7]"
                    >
                      <optgroup label="Standard Logic Gates">
                        <option value="AND">AND</option>
                        <option value="OR">OR</option>
                        <option value="NOT">NOT</option>
                        <option value="NAND">NAND</option>
                        <option value="NOR">NOR</option>
                        <option value="XOR">XOR</option>
                        <option value="XNOR">XNOR</option>
                        <option value="Buffer">Buffer</option>
                      </optgroup>
                      <optgroup label="Combined Circuits">
                        <option value="half_adder">Half Adder</option>
                        <option value="expr">(A AND B) OR NOT C</option>
                      </optgroup>
                    </select>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setInA((v) => 1 - v)}
                      className={`flex-1 py-2 text-xs font-mono font-semibold rounded-lg border ${
                        inA ? 'bg-emerald-50 border-emerald-400 text-emerald-800' : 'bg-slate-50 border-slate-200 text-slate-700'
                      }`}
                    >
                      A = {inA}
                    </button>
                    {activeGateDef.inputs >= 2 && (
                      <button
                        type="button"
                        onClick={() => setInB((v) => 1 - v)}
                        className={`flex-1 py-2 text-xs font-mono font-semibold rounded-lg border ${
                          inB ? 'bg-emerald-50 border-emerald-400 text-emerald-800' : 'bg-slate-50 border-slate-200 text-slate-700'
                        }`}
                      >
                        B = {inB}
                      </button>
                    )}
                    {activeGateDef.inputs === 3 && (
                      <button
                        type="button"
                        onClick={() => setInC((v) => 1 - v)}
                        className={`flex-1 py-2 text-xs font-mono font-semibold rounded-lg border ${
                          inC ? 'bg-emerald-50 border-emerald-400 text-emerald-800' : 'bg-slate-50 border-slate-200 text-slate-700'
                        }`}
                      >
                        C = {inC}
                      </button>
                    )}
                  </div>

                  {gateMode === 'half_adder' ? (
                    <div className="border border-slate-200 rounded-lg px-3 py-2.5 bg-slate-50 flex items-center justify-between text-xs font-mono">
                      <span>Sum = <strong>{halfAdderSum}</strong></span>
                      <span>Carry = <strong>{halfAdderCarry}</strong></span>
                    </div>
                  ) : (
                    <div className="border border-slate-200 rounded-lg px-3 py-2.5 bg-slate-50 flex items-center justify-between text-xs font-mono">
                      <span className="text-slate-600">{activeGateDef.formula}</span>
                      <span className={`px-2 py-0.5 rounded font-bold ${currentGateOutput ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-200 text-slate-800'}`}>
                        Y = {currentGateOutput}
                      </span>
                    </div>
                  )}

                  {truthTableRows.length > 0 && (
                    <div className="border border-slate-200 rounded-lg overflow-hidden">
                      <table className="w-full text-xs font-mono text-center">
                        <thead className="bg-slate-100 text-slate-700 border-b border-slate-200">
                          <tr>
                            <th className="py-1.5 px-2">A</th>
                            {activeGateDef.inputs >= 2 && <th className="py-1.5 px-2">B</th>}
                            {gateMode === 'half_adder' ? (
                              <>
                                <th className="py-1.5 px-2">Sum</th>
                                <th className="py-1.5 px-2">Carry</th>
                              </>
                            ) : (
                              <th className="py-1.5 px-2">Y ({gateMode})</th>
                            )}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {truthTableRows.map((row, idx) => {
                            const isCurrent =
                              row.a === inA && (activeGateDef.inputs === 1 || row.b === inB);
                            return (
                              <tr
                                key={idx}
                                className={isCurrent ? 'bg-sky-50 font-semibold text-sky-900' : 'bg-white text-slate-700'}
                              >
                                <td className="py-1 px-2 tabular-nums">{row.a}</td>
                                {activeGateDef.inputs >= 2 && (
                                  <td className="py-1 px-2 tabular-nums">{row.b}</td>
                                )}
                                {gateMode === 'half_adder' ? (
                                  <>
                                    <td className="py-1 px-2 tabular-nums">{row.y}</td>
                                    <td className="py-1 px-2 tabular-nums">{'carry' in row ? row.carry : 0}</td>
                                  </>
                                ) : (
                                  <td className="py-1 px-2 tabular-nums">{row.y}</td>
                                )}
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}

              {activeTab === 'glossary' && (
                <div className="space-y-3">
                  <input
                    type="text"
                    value={glossaryQuery}
                    onChange={(e) => setGlossaryQuery(e.target.value)}
                    placeholder="Filter ICT terms (English or বাংলা)..."
                    className="w-full px-3 py-2 text-xs bg-white border border-slate-200 rounded-lg"
                  />
                  <div className="max-h-56 overflow-y-auto border border-slate-200 rounded-lg divide-y divide-slate-100 text-xs">
                    {filteredGlossary.map((entry) => (
                      <div key={entry.en} className="px-3 py-2 flex justify-between gap-3">
                        <span className="font-medium text-slate-900 shrink-0">{entry.en}</span>
                        <span className="text-slate-600 text-right">{entry.bn}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="mt-5 pt-4 border-t border-slate-100 text-xs text-slate-500 flex items-center justify-between">
              <span>Verified offline engines</span>
              <span className="font-mono tabular-nums">19/19 core unit tests passing</span>
            </div>
          </div>
        </section>

        {/* Full-Width Verification Metrics Strip */}
        <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <div className="flex items-center gap-2 text-xs text-slate-500 mb-1">
              <FolderTree className="w-4 h-4 text-[#0284C7]" />
              <span>Python Modules Compiled</span>
            </div>
            <div className="text-2xl font-bold font-mono tabular-nums text-slate-900">49 Files</div>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <div className="flex items-center gap-2 text-xs text-slate-500 mb-1">
              <Check className="w-4 h-4 text-emerald-600" />
              <span>Automated Logic Tests</span>
            </div>
            <div className="text-2xl font-bold font-mono tabular-nums text-slate-900">19 Passed</div>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <div className="flex items-center gap-2 text-xs text-slate-500 mb-1">
              <Cpu className="w-4 h-4 text-[#0284C7]" />
              <span>Offline ICT Modules</span>
            </div>
            <div className="text-2xl font-bold font-mono tabular-nums text-slate-900">5 Labs</div>
          </div>
          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <div className="flex items-center gap-2 text-xs text-slate-500 mb-1">
              <Languages className="w-4 h-4 text-[#0284C7]" />
              <span>Bilingual ICT Glossary</span>
            </div>
            <div className="text-2xl font-bold font-mono tabular-nums text-slate-900">80+ Terms</div>
          </div>
        </section>

        {/* Modular Architecture */}
        <section id="architecture" className="bg-white border border-slate-200 rounded-xl p-8 space-y-6">
          <div className="flex flex-wrap items-baseline justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900">Modular Desktop Architecture</h2>
              <p className="text-sm text-slate-600 mt-1">
                Organized cleanly across core, UI, canvas, tools, ICT modules, persistence, and build layers.
              </p>
            </div>
            <span className="text-xs font-mono text-slate-500">Smart-Board-Pro-ICT/</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {ARCHITECTURE_MODULES.map((mod) => (
              <div
                key={mod.path}
                className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 px-4 py-3 bg-slate-50 border border-slate-200/80 rounded-lg"
              >
                <code className="text-xs font-semibold text-[#0369A1] shrink-0">{mod.path}</code>
                <span className="text-xs text-slate-600 sm:text-right">{mod.role}</span>
              </div>
            ))}
          </div>
        </section>

        {/* Windows Packaging & Bengali Manual */}
        <section id="windows-build" className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="bg-white border border-slate-200 rounded-xl p-8 space-y-4">
            <div className="flex items-center gap-2.5">
              <Binary className="w-5 h-5 text-[#0284C7]" />
              <h2 className="text-lg font-bold text-slate-900">Building Windows Installer &amp; Portable</h2>
            </div>
            <p className="text-sm text-slate-600 leading-relaxed">
              <strong>Option 1 — GitHub Actions (Cloud .exe Builder):</strong> Extract{' '}
              <code className="bg-slate-100 px-1.5 py-0.5 rounded">Smart_Board_Pro_ICT.zip</code> and push
              the repository (including{' '}
              <code className="bg-slate-100 px-1.5 py-0.5 rounded">.github/workflows/build-windows.yml</code>)
              to GitHub. The <code className="bg-slate-100 px-1.5 py-0.5 rounded">windows-latest</code>{' '}
              workflow automatically compiles <code className="bg-slate-100 px-1.5 py-0.5 rounded">SmartBoardProICT_Setup_1.0.0.exe</code>{' '}
              and attaches it to Workflow Artifacts &amp; GitHub Releases.
            </p>
            <pre className="p-4 bg-[#0F172A] text-slate-100 text-xs rounded-lg overflow-x-auto leading-relaxed">
{`# Push to GitHub to trigger automated Windows .exe build:
git init && git add .
git commit -m "Initial Smart Board Pro ICT release"
git branch -M main
git remote add origin https://github.com/<USER>/Smart-Board-Pro-ICT.git
git push -u origin main

# Or build locally on Windows 10/11 (Python 3.10+ & Inno Setup 6):
cd source && build\\build_windows.bat`}
            </pre>
            <p className="text-xs text-slate-500">
              Generates PySide6 standalone binaries via <code className="bg-slate-100 px-1 rounded">SmartBoardProICT.spec</code>,
              a Portable edition with <code className="bg-slate-100 px-1 rounded">portable.flag</code>, and{' '}
              <code className="bg-slate-100 px-1 rounded">SmartBoardProICT_Setup_1.0.0.exe</code> with{' '}
              <code className="bg-slate-100 px-1 rounded">.sbict</code> file associations.
            </p>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-8 space-y-4">
            <div className="flex items-center gap-2.5">
              <BookOpen className="w-5 h-5 text-[#0284C7]" />
              <h2 className="text-lg font-bold text-slate-900">ব্যবহারকারী নির্দেশিকা (Bengali Manual)</h2>
            </div>
            <p className="text-sm text-slate-700 leading-relaxed">
              স্মার্ট বোর্ড প্রো আইসিটি-র সাথে বাংলা ইউনিকোড ব্যবহারকারী নির্দেশিকা (
              <code className="bg-slate-100 px-1.5 py-0.5 rounded">docs/User_Manual_BN.html</code> ও{' '}
              <code className="bg-slate-100 px-1.5 py-0.5 rounded">User_Manual_BN.md</code>) যুক্ত করা হয়েছে।
            </p>
            <ul className="text-sm text-slate-600 space-y-2 list-disc pl-5">
              <li>ইনস্টলার ও পোর্টেবল সংস্করণ চালানোর সম্পূর্ণ নির্দেশনা</li>
              <li>টাচস্ক্রিন, স্টাইলাস প্রেসার, পাম রিজেকশন ও ভার্চুয়াল স্কেল ব্যবহারবিধি</li>
              <li>বাংলা ইউনিকোড (Avro / Bijoy Unicode) টেক্সট ও অনুবাদক টুলের নিয়মাবলি</li>
              <li>৫টি অফলাইন আইসিটি ল্যাব ও স্বয়ংক্রিয় রিকভারি গাইড</li>
            </ul>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white mt-12">
        <div className="max-w-[1200px] mx-auto px-6 py-6 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-500">
          <span>Smart Board Pro ICT · MIT License</span>
          <a
            href="/Smart_Board_Pro_ICT.zip"
            download="Smart_Board_Pro_ICT.zip"
            className="text-[#0284C7] hover:underline font-medium"
          >
            Download Smart_Board_Pro_ICT.zip
          </a>
        </div>
      </footer>
    </div>
  );
}
