import type { Metadata } from 'next';
import { Scale, ShieldCheck } from 'lucide-react';

export const metadata: Metadata = {
  title: 'Copyright & Legal | VeriDexa',
  description: 'Copyright, ownership, and legal notice for VeriDexa.',
};

export default function CopyrightPage() {
  return (
    <div className="space-y-6">
      <section className="glass-card rounded-2xl p-6 md:p-8">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-xl icon-box-mint flex items-center justify-center shrink-0">
            <Scale className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#c6f99d]">
              Legal Information
            </p>
            <h1 className="mt-2 text-2xl md:text-3xl font-extrabold text-white">
              Copyright &amp; Legal Notice
            </h1>
            <p className="mt-3 max-w-3xl text-sm leading-6 text-zinc-400">
              VeriDexa is an original software project developed and owned by Kartik
              Jansari. The following notice identifies the project&apos;s copyright
              and use terms.
            </p>
          </div>
        </div>
      </section>

      <section className="grid gap-4 md:grid-cols-2">
        <article className="glass-card rounded-2xl p-6">
          <h2 className="text-lg font-bold text-white">Copyright Ownership</h2>
          <dl className="mt-5 space-y-4 text-sm">
            <div>
              <dt className="text-zinc-500">Copyright</dt>
              <dd className="mt-1 text-zinc-200">© 2026 Kartik Jansari</dd>
            </div>
            <div>
              <dt className="text-zinc-500">Project</dt>
              <dd className="mt-1 text-zinc-200">VeriDexa</dd>
            </div>
            <div>
              <dt className="text-zinc-500">Rights</dt>
              <dd className="mt-1 text-zinc-200">All rights reserved.</dd>
            </div>
          </dl>
        </article>

        <article className="glass-card rounded-2xl p-6">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-[#c6f99d]" />
            <h2 className="text-lg font-bold text-white">Permitted Use</h2>
          </div>
          <p className="mt-5 text-sm leading-6 text-zinc-400">
            This notice reserves all rights in the VeriDexa source code, interface,
            branding, documentation, and associated project materials. No copy,
            modification, redistribution, or commercial use is permitted unless
            written authorization is provided by the copyright owner.
          </p>
        </article>
      </section>

      <section className="glass-card rounded-2xl p-6">
        <h2 className="text-lg font-bold text-white">Third-Party Materials</h2>
        <p className="mt-3 text-sm leading-6 text-zinc-400">
          VeriDexa may include third-party libraries and frameworks that remain
          subject to their respective licenses and copyright notices. Those
          components do not transfer ownership of VeriDexa to any third party.
        </p>
      </section>
    </div>
  );
}
