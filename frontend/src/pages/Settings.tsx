import { useState, useEffect } from 'react';
import { Settings2, Server, Cpu, Wifi, Calendar, Bell, CheckCircle, XCircle } from 'lucide-react';
import { getSettings, type AppSettings } from '../api/dashboard';

export function Settings() {
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getSettings()
      .then(setSettings)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="h-full overflow-y-auto p-6">
        <div className="max-w-3xl mx-auto space-y-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="h-24 rounded-xl bg-surface-2 border border-border animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  if (!settings) {
    return (
      <div className="h-full flex items-center justify-center">
        <p className="text-text-secondary">Failed to load settings. Check server connection.</p>
      </div>
    );
  }

  const serviceItems = [
    { key: 'twilio', label: 'Twilio (Calls/SMS)', icon: Bell },
    { key: 'google_calendar', label: 'Google Calendar', icon: Calendar },
    { key: 'newsapi', label: 'NewsAPI', icon: Server },
    { key: 'searchapi', label: 'SearchAPI', icon: Server },
  ];

  return (
    <div className="h-full overflow-y-auto p-6">
      <div className="max-w-3xl mx-auto">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold text-text-primary">Settings</h1>
          <p className="text-sm text-text-secondary mt-1">
            System configuration (read-only). Edit your .env file to change values.
          </p>
        </div>

        <div className="space-y-6">
          {/* Core */}
          <section className="rounded-xl bg-surface-2 border border-border p-5">
            <div className="flex items-center gap-2 mb-4">
              <Settings2 className="h-4 w-4 text-text-secondary" />
              <h2 className="text-sm font-medium text-text-primary uppercase tracking-wider">Core</h2>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <InfoRow label="App Name" value={settings.app_name} />
              <InfoRow label="Timezone" value={settings.timezone} />
              <InfoRow label="Scheduler" value={settings.scheduler_enabled ? 'Enabled' : 'Disabled'} />
              <InfoRow label="TTS Provider" value={settings.tts_provider || 'none'} />
            </div>
          </section>

          {/* LLM */}
          <section className="rounded-xl bg-surface-2 border border-border p-5">
            <div className="flex items-center gap-2 mb-4">
              <Cpu className="h-4 w-4 text-text-secondary" />
              <h2 className="text-sm font-medium text-text-primary uppercase tracking-wider">Language Model</h2>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <InfoRow label="Model" value={settings.model} />
              <InfoRow label="Ollama URL" value={settings.ollama_url} />
            </div>
          </section>

          {/* IoT */}
          <section className="rounded-xl bg-surface-2 border border-border p-5">
            <div className="flex items-center gap-2 mb-4">
              <Wifi className="h-4 w-4 text-text-secondary" />
              <h2 className="text-sm font-medium text-text-primary uppercase tracking-wider">IoT</h2>
            </div>
            <InfoRow label="Provider" value={settings.iot_provider} />
          </section>

          {/* Services */}
          <section className="rounded-xl bg-surface-2 border border-border p-5">
            <div className="flex items-center gap-2 mb-4">
              <Server className="h-4 w-4 text-text-secondary" />
              <h2 className="text-sm font-medium text-text-primary uppercase tracking-wider">External Services</h2>
            </div>
            <div className="space-y-3">
              {serviceItems.map(({ key, label, icon: Icon }) => {
                const configured = settings.services[key] ?? false;
                return (
                  <div key={key} className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Icon className="h-4 w-4 text-text-tertiary" />
                      <span className="text-sm text-text-primary">{label}</span>
                    </div>
                    {configured ? (
                      <span className="flex items-center gap-1 text-xs text-success">
                        <CheckCircle className="h-3 w-3" /> Connected
                      </span>
                    ) : (
                      <span className="flex items-center gap-1 text-xs text-text-tertiary">
                        <XCircle className="h-3 w-3" /> Not configured
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-xs text-text-tertiary mb-0.5">{label}</p>
      <p className="text-sm text-text-primary font-mono">{value}</p>
    </div>
  );
}
