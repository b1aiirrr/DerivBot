import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabaseClient'

export const useLiveSignals = (limit = 50) => {
    const [signals, setSignals] = useState([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        // 1. Fetch initial signals
        const fetchSignals = async () => {
            const { data, error } = await supabase
                .from('system_logs')
                .select('*')
                .eq('level', 'SIGNAL')
                .order('timestamp', { ascending: false })
                .limit(limit)

            if (error) {
                console.error('Error fetching signals:', error)
            } else {
                setSignals(data)
            }
            setLoading(false)
        }

        fetchSignals()

        // 2. Subscribe to real-time updates
        const channel = supabase
            .channel('realtime_signals')
            .on(
                'postgres_changes',
                {
                    event: 'INSERT',
                    schema: 'public',
                    table: 'system_logs',
                    filter: "level=eq.SIGNAL",
                },
                (payload) => {
                    setSignals((prev) => [payload.new, ...prev.slice(0, limit - 1)])
                }
            )
            .subscribe()

        return () => {
            supabase.removeChannel(channel)
        }
    }, [limit])

    return { signals, loading }
}
