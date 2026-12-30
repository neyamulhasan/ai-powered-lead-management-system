import { useEffect, useState, type FormEvent } from "react";
import type { Lead, LeadPayload, LeadStatus } from "../types/lead";

interface LeadFormModalProps {
  isOpen: boolean;
  initialLead: Lead | null;
  submitting: boolean;
  error: string | null;
  onClose: () => void;
  onSubmit: (payload: LeadPayload) => Promise<void>;
}

const STATUS_OPTIONS: LeadStatus[] = ["New", "Contacted", "Qualified", "Closed"];

export function LeadFormModal({
  isOpen,
  initialLead,
  submitting,
  error,
  onClose,
  onSubmit,
}: LeadFormModalProps) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [company, setCompany] = useState("");
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState<LeadStatus>("New");

  useEffect(() => {
    if (initialLead) {
      setName(initialLead.name);
      setEmail(initialLead.email);
      setPhone(initialLead.phone ?? "");
      setCompany(initialLead.company ?? "");
      setMessage(initialLead.message);
      setStatus(initialLead.status);
    } else {
      setName("");
      setEmail("");
      setPhone("");
      setCompany("");
      setMessage("");
      setStatus("New");
    }
  }, [initialLead, isOpen]);

  if (!isOpen) return null;

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const cleanedPhone = phone.trim();
    const cleanedCompany = company.trim();
    await onSubmit({
      name: name.trim(),
      email: email.trim(),
      phone: initialLead ? cleanedPhone || null : cleanedPhone || undefined,
      company: initialLead ? cleanedCompany || null : cleanedCompany || undefined,
      message: message.trim(),
      status,
    });
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-lg bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between border-b border-slate-200 pb-3">
          <h2 className="text-lg font-semibold text-slate-900">
            {initialLead ? "Edit Lead" : "Create New Lead"}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded px-2 py-1 text-sm text-slate-500 hover:bg-slate-100"
          >
            Close
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          {error && (
            <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
              {error}
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="lead-name" className="block text-sm font-medium text-slate-700">
                Name *
              </label>
              <input
                id="lead-name"
                name="name"
                type="text"
                autoComplete="name"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Jane Doe"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="lead-email" className="block text-sm font-medium text-slate-700">
                Email *
              </label>
              <input
                id="lead-email"
                name="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="jane@company.com"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="lead-phone" className="block text-sm font-medium text-slate-700">
                Phone
              </label>
              <input
                id="lead-phone"
                name="phone"
                type="text"
                autoComplete="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+1-555-0100"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="lead-company" className="block text-sm font-medium text-slate-700">
                Company
              </label>
              <input
                id="lead-company"
                name="company"
                type="text"
                autoComplete="organization"
                value={company}
                onChange={(e) => setCompany(e.target.value)}
                placeholder="Acme Corp"
                className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label htmlFor="lead-status" className="block text-sm font-medium text-slate-700">
              Status
            </label>
            <select
              id="lead-status"
              name="status"
              value={status}
              onChange={(e) => setStatus(e.target.value as LeadStatus)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              {STATUS_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="lead-message" className="block text-sm font-medium text-slate-700">
              Message *
            </label>
            <textarea
              id="lead-message"
              name="message"
              required
              rows={4}
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="Tell us about the customer inquiry..."
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div className="flex items-center justify-end gap-2 border-t border-slate-200 pt-3">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {submitting
                ? initialLead
                  ? "Saving..."
                  : "Creating & Analyzing..."
                : initialLead
                  ? "Save Changes"
                  : "Create Lead"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
