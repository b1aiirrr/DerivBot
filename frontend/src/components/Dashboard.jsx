import React, { useState, useEffect } from 'react';
import {
    Activity,
    TrendingUp,
    AlertOctagon,
    History,
    ShieldCheck,
    Eye,
    EyeOff,
    Zap
} from 'lucide-react';
import {
    AreaChart,
    Area,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    ResponsiveContainer
} from 'recharts';
import axios from 'axios';
import { useLiveSignals } from '../hooks/useLiveSignals';
import { supabase } from '../lib/supabaseClient';

const Dashboard = () => {
    const { signals, loading: signalsLoading } = useLiveSignals(20);
    const [metrics, setMetrics] = useState({
        win_rate: 0,
        current_drawdown: 0,
        total_trades: 0,
        open_positions: 0,
        status: 'connecting'
    });
    const [trades, setTrades] = useState([]);
    const [showBalance, setShowBalance] = useState(false);
    const [balance, setBalance] = useState(0);

    // Fetch metrics from FastAPI
    useEffect(() => {
        const fetchMetrics = async () => {
            try {
                const response = await axios.get('http://localhost:8000/metrics');
                setMetrics(response.data);
            } catch (error) {
                console.error('Failed to fetch metrics:', error);
            }
        };

        const fetchTrades = async () => {
            const { data, error } = await supabase
                .from('trades')
                .select('*')
                .order('timestamp', { ascending: false })
                .limit(10);
            if (data) setTrades(data);
        };

        fetchMetrics();
        fetchTrades();
        const interval = setInterval(fetchMetrics, 5000);
        return () => clearInterval(interval);
    }, []);

    return (
        <div className="min-h-screen p-6 space-y-6">
            {/* Header */}
            <header className="flex justify-between items-center border-b border-border pb-4">
                <div className="flex items-center gap-3">
                    <div className={`h-3 w-3 rounded-full ${metrics.status === 'active' ? 'bg-success animate-pulse' : 'bg-error'}`} />
                    <h1 className="text-xl font-bold tracking-tight">ALGO-TRADER <span className="text-accent text-sm font-mono ml-2">v1.2.0</span></h1>
                </div>

                <div className="flex items-center gap-6">
                    <div className="flex items-center gap-2 cursor-pointer select-none" onClick={() => setShowBalance(!showBalance)}>
                        {showBalance ? <Eye size={16} /> : <EyeOff size={16} />}
                        <span className="font-mono text-lg">
                            {showBalance ? `$${balance.toLocaleString()}` : "$ ••••••"}
                        </span>
                    </div>
                    <div className="px-3 py-1 bg-card border border-border rounded text-xs font-mono uppercase">
                        Status: <span className={metrics.status === 'active' ? "text-success" : "text-error"}>{metrics.status}</span>
                    </div>
                </div>
            </header>

            {/* Metrics Row */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <MetricCard title="Win Rate" value={`${metrics.win_rate}%`} icon={<TrendingUp className="text-success" />} />
                <MetricCard title="Drawdown" value={`${metrics.current_drawdown}%`} icon={<AlertOctagon className="text-error" />} />
                <MetricCard title="Active Trades" value={metrics.open_positions} icon={<Activity className="text-accent" />} />
                <MetricCard title="Total PnL" value="+$1,240.50" icon={<ShieldCheck className="text-success" />} />
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Profit Curve */}
                <div className="lg:col-span-2 terminal-card min-h-[400px]">
                    <div className="flex justify-between mb-4">
                        <h2 className="flex items-center gap-2 font-semibold"><Activity size={18} /> Performance Curve</h2>
                    </div>
                    <div className="h-[350px] w-full">
                        <ResponsiveContainer width="100%" height="100%">
                            <AreaChart data={trades.slice().reverse()}>
                                <defs>
                                    <linearGradient id="colorPnL" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 3" stroke="#262626" />
                                <XAxis dataKey="timestamp" hide />
                                <YAxis stroke="#525252" fontSize={12} />
                                <Tooltip
                                    contentStyle={{ backgroundColor: '#141414', border: '1px solid #262626' }}
                                    itemStyle={{ color: '#3b82f6' }}
                                />
                                <Area type="monotone" dataKey="profit_loss" stroke="#3b82f6" fillOpacity={1} fill="url(#colorPnL)" />
                            </AreaChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Live Signal Feed */}
                <div className="terminal-card">
                    <h2 className="flex items-center gap-2 font-semibold mb-4"><Zap size={18} /> Live Signal Feed</h2>
                    <div className="space-y-2 overflow-y-auto max-h-[350px] pr-2 custom-scrollbar">
                        {signals.map((sig, idx) => (
                            <div key={sig.id} className={`p-3 border-l-2 ${idx === 0 ? 'border-accent flash-new' : 'border-border'} bg-accent/5 rounded-r-md`}>
                                <div className="flex justify-between text-xs mb-1">
                                    <span className="font-mono text-accent">{sig.module}</span>
                                    <span className="text-zinc-500">{new Date(sig.timestamp).toLocaleTimeString()}</span>
                                </div>
                                <p className="text-sm font-medium">{sig.message}</p>
                            </div>
                        ))}
                        {signalsLoading && <p className="text-sm text-center text-zinc-500 italic">Listening for market opportunities...</p>}
                    </div>
                </div>
            </div>

            {/* Trade History */}
            <div className="terminal-card">
                <h2 className="flex items-center gap-2 font-semibold mb-4"><History size={18} /> Trade History</h2>
                <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                        <thead className="text-zinc-500 border-b border-border uppercase text-xs">
                            <tr>
                                <th className="pb-3 font-medium">Timestamp</th>
                                <th className="pb-3 font-medium">Symbol</th>
                                <th className="pb-3 font-medium">Type</th>
                                <th className="pb-3 font-medium">Stake</th>
                                <th className="pb-3 font-medium">Entry/Exit</th>
                                <th className="pb-3 font-medium">Result</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-border">
                            {trades.map((trade) => (
                                <tr key={trade.id} className="hover:bg-zinc-900/50">
                                    <td className="py-3 font-mono text-xs">{new Date(trade.timestamp).toLocaleString()}</td>
                                    <td className="py-3 font-semibold">{trade.symbol}</td>
                                    <td className="py-3">
                                        <span className={`px-2 py-0.5 rounded text-[10px] uppercase font-bold ${trade.contract_type === 'buy' ? 'bg-success/10 text-success' : 'bg-error/10 text-error'}`}>
                                            {trade.contract_type}
                                        </span>
                                    </td>
                                    <td className="py-3 font-mono">${trade.stake}</td>
                                    <td className="py-3 font-mono text-zinc-400">{trade.entry_price} / {trade.exit_price || '-'}</td>
                                    <td className={`py-3 font-bold ${trade.profit_loss >= 0 ? 'text-success' : 'text-error'}`}>
                                        {trade.profit_loss ? `$${trade.profit_loss}` : 'OPEN'}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
};

const MetricCard = ({ title, value, icon }) => (
    <div className="terminal-card flex items-center gap-4">
        <div className="p-2 bg-zinc-900 rounded-md">
            {icon}
        </div>
        <div>
            <p className="text-xs text-zinc-500 uppercase font-medium tracking-wider">{title}</p>
            <p className="text-2xl font-bold font-mono">{value}</p>
        </div>
    </div>
);

export default Dashboard;
