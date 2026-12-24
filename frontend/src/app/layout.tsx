import type { Metadata } from 'next';
import { Plus_Jakarta_Sans } from 'next/font/google';
import './globals.css';
import { AppShell } from '@/components/layout/AppShell';

const jakarta = Plus_Jakarta_Sans({ subsets: ['latin'], weight: ['400', '500', '600', '700', '800'] });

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
      <body className={`${jakarta.className} bg-[#080a08] text-zinc-100 min-h-screen selection:bg-[#c6f99d] selection:text-[#080a08]`}>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
