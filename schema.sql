-- Trades table to log all executed trades
CREATE TABLE IF NOT EXISTS trades (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    symbol TEXT NOT NULL,
    contract_type TEXT NOT NULL,
    stake DECIMAL NOT NULL,
    entry_price DECIMAL,
    exit_price DECIMAL,
    profit_loss DECIMAL,
    status TEXT NOT NULL, -- 'open', 'won', 'lost', 'cancelled'
    entry_tick_id BIGINT,
    exit_tick_id BIGINT,
    metadata JSONB
);

-- System logs table for errors, signals, and events
CREATE TABLE IF NOT EXISTS system_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    level TEXT NOT NULL, -- 'INFO', 'WARNING', 'ERROR', 'SIGNAL'
    module TEXT NOT NULL,
    message TEXT NOT NULL,
    details JSONB
);

-- Indices for performance
CREATE INDEX IF NOT EXISTS idx_trades_timestamp ON trades(timestamp);
CREATE INDEX IF NOT EXISTS idx_system_logs_timestamp ON system_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_system_logs_level ON system_logs(level);
