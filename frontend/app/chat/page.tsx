'use client';

import React, { useState, useRef, useEffect } from 'react';
import { useAuth } from '@/context/AuthContext';
import { useRouter } from 'next/navigation';
import api from '@/lib/api';
import { motion, AnimatePresence } from 'framer-motion';
import { MessageCircle, Plus, Trash2, AlertCircle, ChevronDown, X, Settings, Send, Menu, Sparkles } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import Modal from '@/components/Modal';
import 'katex/dist/katex.min.css';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  sources?: string[];
  confidence?: number;
  hallucination_warning?: string;
}

interface ModelOption {
  provider: string;
  model: string;
  available: boolean;
  display_name: string;
}

interface ChatSession {
  id: number;
  title: string;
  created_at: string;
}

export default function ChatPage() {
  const { token, isLoading: isLoadingAuth } = useAuth();
  const router = useRouter();
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  
  // Model & Session State
  const [models, setModels] = useState<ModelOption[]>([]);
  const [selectedModel, setSelectedModel] = useState<string>('');
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [currentSessionId, setCurrentSessionId] = useState<number | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  
  // Modal State
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [sessionToDelete, setSessionToDelete] = useState<number | null>(null);

  useEffect(() => {
    if (!isLoadingAuth && !token) {
      router.push('/login');
    }
  }, [isLoadingAuth, token, router]);

  useEffect(() => {
    if (token) {
      api.get('/api/v1/chat/models').then(res => {
        setModels(res.data.models);
      }).catch(console.error);
      
      api.get('/api/v1/chat/sessions').then(res => {
        setSessions(res.data);
      }).catch(console.error);
    }
  }, [token]);

  useEffect(() => {
    if (error) {
      const timer = setTimeout(() => setError(null), 5000);
      return () => clearTimeout(timer);
    }
  }, [error]);

  useEffect(() => {
    if (messagesContainerRef.current) {
      messagesContainerRef.current.scrollTo({
        top: messagesContainerRef.current.scrollHeight,
        behavior: 'smooth'
      });
    }
  }, [messages, isTyping]);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 200) + 'px';
    }
  }, [input]);

  const loadSession = async (sessionId: number) => {
    try {
      const res = await api.get(`/api/v1/chat/sessions/${sessionId}/messages`);
      const loadedMessages = res.data.map((m: any) => ({
        role: m.role,
        content: m.content,
        sources: []
      }));
      setMessages(loadedMessages);
      setCurrentSessionId(sessionId);
    } catch (err) {
      console.error('Failed to load session', err);
    }
  };

  const startNewChat = () => {
    setMessages([]);
    setCurrentSessionId(null);
  };

  const confirmDeleteSession = (sessionId: number) => {
    setSessionToDelete(sessionId);
    setDeleteModalOpen(true);
  };

  const deleteSession = async () => {
    if (!sessionToDelete) return;
    try {
      await api.delete(`/api/v1/chat/sessions/${sessionToDelete}`);
      setSessions(sessions.filter(s => s.id !== sessionToDelete));
      if (currentSessionId === sessionToDelete) {
        startNewChat();
      }
    } catch (err) {
      console.error('Failed to delete session', err);
      setError('Failed to delete chat session');
    }
    setDeleteModalOpen(false);
    setSessionToDelete(null);
  };

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!input.trim()) return;
    
    if (!selectedModel) {
      setError('Please select a model before chatting.');
      return;
    }
    
    setError(null);
    const userMsg: Message = { role: 'user', content: input };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsTyping(true);

    try {
      const res = await api.post('/api/v1/chat/', {
        message: userMsg.content,
        model: selectedModel,
        session_id: currentSessionId
      });

      if (res.data.error) {
        setError(res.data.error);
        setMessages(prev => [...prev, { role: 'assistant', content: `Error: ${res.data.error}` }]);
      } else {
        const aiMsg: Message = {
          role: 'assistant',
          content: res.data.reply,
          sources: res.data.sources,
          confidence: res.data.confidence,
          hallucination_warning: res.data.hallucination_warning
        };
        setMessages(prev => [...prev, aiMsg]);
        
        if (!currentSessionId && res.data.session_id) {
          setCurrentSessionId(res.data.session_id);
          api.get('/api/v1/chat/sessions').then(r => setSessions(r.data)).catch(console.error);
        }
      }
    } catch (err: any) {
      const errorMsg = err?.response?.data?.detail || "Sorry, I encountered an error.";
      setError(errorMsg);
      setMessages(prev => [...prev, { role: 'assistant', content: `Error: ${errorMsg}` }]);
    } finally {
      setIsTyping(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const getConfidenceColor = (confidence: number) => {
    if (confidence >= 70) return 'text-green-400';
    if (confidence >= 50) return 'text-yellow-400';
    return 'text-red-400';
  };

  if (isLoadingAuth) return null;

  return (
    <div className="flex h-screen bg-[#0a0a0a] text-white overflow-hidden">
      {/* Delete Modal */}
      <Modal
        isOpen={deleteModalOpen}
        onClose={() => setDeleteModalOpen(false)}
        title="Delete Chat"
        actions={
          <>
            <button onClick={() => setDeleteModalOpen(false)} className="px-4 py-2 bg-gray-800 hover:bg-gray-700 rounded-lg transition-colors">Cancel</button>
            <button onClick={deleteSession} className="px-4 py-2 bg-red-600 hover:bg-red-500 rounded-lg transition-colors">Delete</button>
          </>
        }
      >
        <p className="text-gray-400">Are you sure you want to delete this chat?</p>
      </Modal>

      {/* Sidebar */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.aside
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: 280, opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            className="bg-[#111111] border-r border-gray-800/50 flex flex-col overflow-hidden"
          >
            <div className="p-3 border-b border-gray-800/50">
              <button
                onClick={startNewChat}
                className="w-full flex items-center justify-center gap-2 bg-white/5 hover:bg-white/10 border border-gray-700/50 text-white py-3 px-4 rounded-xl transition-all"
              >
                <Plus className="w-4 h-4" /> New Chat
              </button>
            </div>
            
            <div className="flex-1 overflow-y-auto p-2 space-y-1 scrollbar-thin scrollbar-thumb-gray-700 scrollbar-track-transparent">
              {sessions.length === 0 && (
                <p className="text-gray-500 text-sm text-center py-8">No chat history</p>
              )}
              {sessions.map(session => (
                <div
                  key={session.id}
                  className={`group flex items-center justify-between p-3 rounded-lg cursor-pointer transition-all ${
                    currentSessionId === session.id ? 'bg-white/10' : 'hover:bg-white/5'
                  }`}
                  onClick={() => loadSession(session.id)}
                >
                  <div className="flex items-center gap-3 min-w-0 flex-1">
                    <MessageCircle className="w-4 h-4 text-gray-500 flex-shrink-0" />
                    <span className="text-sm truncate text-gray-300">{session.title}</span>
                  </div>
                  <button
                    onClick={(e) => { e.stopPropagation(); confirmDeleteSession(session.id); }}
                    className="opacity-0 group-hover:opacity-100 p-1.5 hover:bg-red-500/20 rounded transition-all"
                  >
                    <Trash2 className="w-4 h-4 text-gray-500 hover:text-red-400" />
                  </button>
                </div>
              ))}
            </div>
            
            <div className="p-3 border-t border-gray-800/50">
              <button
                onClick={() => router.push('/settings')}
                className="w-full flex items-center gap-3 p-3 rounded-lg hover:bg-white/5 text-gray-400 hover:text-white transition-all"
              >
                <Settings className="w-4 h-4" />
                <span className="text-sm">Settings</span>
              </button>
            </div>
          </motion.aside>
        )}
      </AnimatePresence>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="flex-none h-14 border-b border-gray-800/50 bg-[#0a0a0a]/80 backdrop-blur-xl flex items-center px-4 gap-4">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2 hover:bg-white/5 rounded-lg transition-colors"
          >
            <Menu className="w-5 h-5 text-gray-400" />
          </button>
          
          <button
            onClick={() => router.push('/dashboard')}
            className="p-2 hover:bg-white/5 rounded-lg transition-colors"
          >
            <X className="w-5 h-5 text-gray-400" />
          </button>
          
          <div className="flex items-center gap-2">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <span className="font-semibold text-lg">LawRAG</span>
          </div>
          
          <div className="flex-1" />
          
          {/* Model Selector */}
          <div className="relative">
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="appearance-none bg-white/5 border border-gray-700/50 rounded-lg px-4 py-2 pr-10 text-sm focus:outline-none focus:border-blue-500/50 cursor-pointer hover:bg-white/10 transition-colors"
            >
              <option value="" className="bg-gray-900">Select Model...</option>
              {models.map(m => (
                <option 
                  key={`${m.provider}:${m.model}`} 
                  value={`${m.provider}:${m.model}`}
                  disabled={!m.available}
                  className="bg-gray-900"
                >
                  {m.display_name} {!m.available && '(No API Key)'}
                </option>
              ))}
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" />
          </div>
        </header>

        {/* Error Banner */}
        <AnimatePresence>
          {error && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="bg-red-500/10 border-b border-red-500/20 px-4 py-3 flex items-center gap-2 text-red-400"
            >
              <AlertCircle className="w-4 h-4 flex-shrink-0" />
              <span className="text-sm flex-1">{error}</span>
              <button onClick={() => setError(null)} className="text-red-400 hover:text-red-300 p-1">×</button>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Messages */}
        <div 
          ref={messagesContainerRef}
          className="flex-1 overflow-y-auto scrollbar-thin scrollbar-thumb-gray-700/50 scrollbar-track-transparent"
        >
          <div className="max-w-4xl mx-auto px-4 py-6 space-y-6">
            {messages.length === 0 && (
              <div className="flex flex-col items-center justify-center h-[60vh] text-center">
                <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center mb-6">
                  <Sparkles className="w-8 h-8 text-white" />
                </div>
                <h1 className="text-2xl font-semibold mb-2">LawRAG Legal Assistant</h1>
                <p className="text-gray-500 max-w-md mb-6">
                  Ask questions about your legal documents. I specialize exclusively in legal matters including laws, court cases, regulations, and contracts.
                </p>
                {!selectedModel && (
                  <p className="text-yellow-500/80 text-sm flex items-center gap-2">
                    <AlertCircle className="w-4 h-4" />
                    Please select a model above to start chatting
                  </p>
                )}
              </div>
            )}
            
            {messages.map((msg, idx) => (
              <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`relative max-w-[85%] ${msg.role === 'user' ? '' : 'w-full'}`}>
                  {/* Assistant Avatar */}
                  {msg.role === 'assistant' && (
                    <div className="flex items-start gap-4">
                      <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
                        <Sparkles className="w-4 h-4 text-white" />
                      </div>
                      <div className="flex-1 min-w-0">
                        {/* Confidence Badge */}
                        {msg.confidence !== undefined && (
                          <div className="flex items-center gap-2 mb-2">
                            <span className={`text-xs font-medium ${getConfidenceColor(msg.confidence)}`}>
                              {msg.confidence.toFixed(0)}% confidence
                            </span>
                            {msg.hallucination_warning && (
                              <span className="text-xs text-orange-400">{msg.hallucination_warning}</span>
                            )}
                          </div>
                        )}
                        
                        {/* Message Content */}
                        <div className="prose prose-invert prose-sm max-w-none prose-p:leading-relaxed prose-pre:bg-gray-900 prose-pre:border prose-pre:border-gray-800 prose-code:text-blue-400 prose-headings:text-white prose-strong:text-white">
                          <ReactMarkdown 
                            remarkPlugins={[remarkGfm, remarkMath]} 
                            rehypePlugins={[rehypeKatex]}
                          >
                            {msg.content}
                          </ReactMarkdown>
                        </div>
                        
                        {/* Sources */}
                        {msg.sources && msg.sources.length > 0 && (
                          <div className="mt-4 pt-3 border-t border-gray-800/50">
                            <p className="text-xs text-gray-500 mb-2">Sources:</p>
                            <div className="flex flex-wrap gap-2">
                              {msg.sources.map((src, i) => (
                                <span key={i} className="text-xs bg-white/5 px-2 py-1 rounded text-gray-400 border border-gray-800/50">
                                  {src}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                  
                  {/* User Message */}
                  {msg.role === 'user' && (
                    <div className="bg-blue-600 text-white rounded-2xl rounded-tr-md px-4 py-3">
                      <p className="whitespace-pre-wrap">{msg.content}</p>
                    </div>
                  )}
                </div>
              </div>
            ))}
            
            {/* Typing Indicator */}
            {isTyping && (
              <div className="flex items-start gap-4">
                <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
                  <Sparkles className="w-4 h-4 text-white" />
                </div>
                <div className="flex items-center gap-1 py-3">
                  <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                  <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                  <div className="w-2 h-2 bg-gray-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Input Area */}
        <div className="flex-none p-4 border-t border-gray-800/50 bg-[#0a0a0a]">
          <div className="max-w-4xl mx-auto">
            <form onSubmit={handleSend} className="relative">
              <div className="relative bg-[#1a1a1a] rounded-2xl border border-gray-800/50 focus-within:border-gray-700 transition-colors">
                <textarea
                  ref={textareaRef}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder={selectedModel ? "Ask a legal question..." : "Select a model first..."}
                  disabled={!selectedModel}
                  rows={1}
                  className="w-full bg-transparent text-white px-4 py-4 pr-14 focus:outline-none placeholder-gray-500 disabled:opacity-50 resize-none max-h-48 scrollbar-thin scrollbar-thumb-gray-700"
                />
                <button
                  type="submit"
                  disabled={!input.trim() || isTyping || !selectedModel}
                  className="absolute right-2 bottom-2 p-2 bg-white text-black rounded-lg hover:bg-gray-200 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
                >
                  <Send className="w-5 h-5" />
                </button>
              </div>
              <p className="text-xs text-gray-600 text-center mt-2">
                LawRAG specializes in legal research. Responses are grounded in your uploaded documents.
              </p>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
