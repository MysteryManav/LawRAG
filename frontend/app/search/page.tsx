'use client';

import React, { useState } from 'react';
import { useAuth } from '@/context/AuthContext';
import api from '@/lib/api';
import { useRouter } from 'next/navigation';
import { motion, AnimatePresence } from 'framer-motion';

interface SearchResult {
  type: 'semantic' | 'keyword';
  score: number;
  text: string;
  doc_id: number;
  chunk_index?: number;
  filename?: string;
}

export default function SearchPage() {
  const { token, isLoading: isLoadingAuth } = useAuth();
  const router = useRouter();
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);

  // Auth protection could be moved to a Layout or reused wrapper
  React.useEffect(() => {
    if (!isLoadingAuth && !token) {
      router.push('/login');
    }
  }, [isLoadingAuth, token, router]);

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!query.trim()) return;

    setIsSearching(true);
    try {
      const res = await api.get('/api/v1/search/', {
        params: { q: query }
      });
      setResults(res.data);
    } catch (err) {
      console.error("Search failed", err);
    } finally {
      setIsSearching(false);
    }
  };

  if (isLoadingAuth) return null;

  return (
    <div className="min-h-screen bg-black text-white selection:bg-gray-800">
        <nav className="border-b border-gray-800 bg-black/50 backdrop-blur-xl sticky top-0 z-50">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="flex items-center justify-between h-16">
                    <div className="flex items-center gap-2 cursor-pointer" onClick={() => router.push('/dashboard')}>
                        <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-gray-100 to-gray-500 flex items-center justify-center">
                            <span className="font-bold text-black">L</span>
                        </div>
                        <span className="font-bold text-xl tracking-tight">LawRAG</span>
                    </div>
                </div>
            </div>
        </nav>

        <main className="max-w-4xl mx-auto px-4 py-16">
            <div className="text-center mb-12">
                <h1 className="text-4xl font-bold mb-4 bg-clip-text text-transparent bg-gradient-to-br from-white to-gray-400">
                    Legal Intelligence Search
                </h1>
                <p className="text-gray-400 text-lg">
                    Hybrid vector & keyword search across your document library.
                </p>
            </div>

            <form onSubmit={handleSearch} className="mb-12 relative">
                <div className="relative group">
                    <div className="absolute -inset-1 bg-gradient-to-r from-blue-600 to-purple-600 rounded-2xl blur opacity-25 group-hover:opacity-50 transition duration-1000 group-hover:duration-200"></div>
                    <input
                        type="text"
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                        placeholder="Ask a question or search for keywords..."
                        className="relative w-full bg-gray-900 border border-gray-800 text-white text-lg rounded-xl px-6 py-4 focus:outline-none focus:border-gray-600 placeholder-gray-500 shadow-xl"
                    />
                    <button
                        type="submit"
                        disabled={isSearching}
                        className="absolute right-3 top-3 bottom-3 bg-white text-black font-semibold px-6 rounded-lg hover:bg-gray-200 transition-colors disabled:opacity-50"
                    >
                        {isSearching ? 'Searching...' : 'Search'}
                    </button>
                </div>
            </form>

            <div className="space-y-6">
                <AnimatePresence>
                    {results.map((result, idx) => (
                        <motion.div
                            key={idx}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -20 }}
                            transition={{ delay: idx * 0.05 }}
                            className="bg-gray-900/50 border border-gray-800 rounded-xl p-6 hover:border-gray-700 transition-all"
                        >
                            <div className="flex items-center justify-between mb-3">
                                <div className="flex items-center gap-2">
                                    <span className={`text-xs px-2 py-1 rounded-full border ${
                                        result.type === 'semantic' 
                                        ? 'bg-purple-500/10 border-purple-500/20 text-purple-400' 
                                        : 'bg-blue-500/10 border-blue-500/20 text-blue-400'
                                    }`}>
                                        {result.type === 'semantic' ? 'Semantic Match' : 'Keyword Match'}
                                    </span>
                                    <span className="text-xs text-gray-500">Score: {result.score.toFixed(3)}</span>
                                </div>
                                {result.filename && <span className="text-xs text-gray-400">{result.filename}</span>}
                            </div>
                            
                            <p className="text-gray-300 leading-relaxed font-serif">
                                {result.text}
                            </p>
                        </motion.div>
                    ))}
                </AnimatePresence>
                
                {!isSearching && results.length === 0 && query && (
                    <div className="text-center text-gray-500 py-12">
                        No results found. Try a different query.
                    </div>
                )}
            </div>
        </main>
    </div>
  );
}
