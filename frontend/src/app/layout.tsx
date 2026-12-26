import type { Metadata } from 'next';
import './globals.css';
import { AppShell } from '@/components/layout/AppShell';

export const metadata: Metadata = {
  title: 'VeriDexa | AI-Powered Compliance & Risk Review Harness',
  description: 'Evidence-grounded compliance review platform for NIST CSF 2.0 and India DPDP 2023',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="font-sans bg-[#080a08] text-zinc-100 min-h-screen selection:bg-[#c6f99d] selection:text-[#080a08]">
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
