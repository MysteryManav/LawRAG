'use client';
import React, { useEffect, useState } from 'react';
import { useAuth } from '@/context/AuthContext';
import { useRouter } from 'next/navigation';
import { motion } from 'framer-motion';
import FileUpload from '@/components/FileUpload';
import Modal from '@/components/Modal';
import api from '@/lib/api';
import { FileText, Calendar, MessageCircle, Settings, Trash2, Edit3 } from 'lucide-react';

interface Document {
  id: number;
  title: string;
  filename: string;
  file_url: string;
  created_at: string;
  ocr_status?: string;
  embedding_status?: string;
  extracted_text?: string;
}

export default function DashboardPage() {
  const { user, logout, isLoading: isLoadingAuth, token } = useAuth();
  const router = useRouter();
  const [documents, setDocuments] = useState<Document[]>([]);
  
  // Modal State
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [renameModalOpen, setRenameModalOpen] = useState(false);
  const [logoutModalOpen, setLogoutModalOpen] = useState(false);
  const [selectedDocId, setSelectedDocId] = useState<number | null>(null);
  const [newTitle, setNewTitle] = useState('');

  useEffect(() => {
    // Auth Check
    if (!isLoadingAuth && !token) {
      router.push('/login');
    }
  }, [isLoadingAuth, token, router]);

  const fetchDocuments = async () => {
    try {
      const res = await api.get('/api/v1/documents/');
      console.log('[DEBUG] Documents received:', res.data);
      console.log('[DEBUG] First doc ocr_status:', res.data[0]?.ocr_status);
      setDocuments(res.data);
    } catch (err) {
      console.error("Failed to fetch documents", err);
    }
  };

  useEffect(() => {
    if (token) {
      fetchDocuments();
      // Poll every 5 seconds to update status
      const interval = setInterval(fetchDocuments, 5000);
      return () => clearInterval(interval);
    }
  }, [token]);

  const handleDownload = async (docId: number, title: string) => {
      try {
        const response = await api.get(`/api/v1/documents/${docId}/download`, {
            responseType: 'blob',
        });
        const url = window.URL.createObjectURL(new Blob([response.data]));
        const link = document.createElement('a');
        link.href = url;
        link.setAttribute('download', title);
        document.body.appendChild(link);
        link.click();
        link.parentNode?.removeChild(link);
        window.URL.revokeObjectURL(url);
      } catch (err) {
        console.error("Download failed", err);
        // Fallback or alert
      }
  };

  const confirmDelete = (docId: number) => {
    setSelectedDocId(docId);
    setDeleteModalOpen(true);
  };

  const handleDelete = async () => {
    if (!selectedDocId) return;
    try {
      await api.delete(`/api/v1/documents/${selectedDocId}`);
      setDocuments(documents.filter(d => d.id !== selectedDocId));
    } catch (err) {
      console.error("Delete failed", err);
    }
    setDeleteModalOpen(false);
    setSelectedDocId(null);
  };

  const openRenameModal = (docId: number, currentTitle: string) => {
    setSelectedDocId(docId);
    setNewTitle(currentTitle);
    setRenameModalOpen(true);
  };

  const handleRename = async () => {
    if (!selectedDocId || !newTitle.trim()) return;
    try {
      const res = await api.patch(`/api/v1/documents/${selectedDocId}`, { title: newTitle });
      setDocuments(documents.map(d => d.id === selectedDocId ? res.data : d));
    } catch (err) {
      console.error("Rename failed", err);
    }
    setRenameModalOpen(false);
    setSelectedDocId(null);
    setNewTitle('');
  };

  if (isLoadingAuth) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-black">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-white"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-black text-white selection:bg-gray-800">
      <nav className="border-b border-gray-800 bg-black/50 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-gray-100 to-gray-500 flex items-center justify-center">
                 <span className="font-bold text-black">L</span>
              </div>
              <span className="font-bold text-xl tracking-tight">LawRAG</span>
            </div>
            <div className="flex items-center gap-4">
              <button 
                onClick={() => router.push('/settings')}
                className="p-2 hover:bg-gray-800 rounded-lg text-gray-400 hover:text-white transition-colors"
                title="Settings"
              >
                <Settings className="w-5 h-5" />
              </button>
              {user && <span className="text-sm text-gray-400">Welcome, {user.full_name || user.email}</span>}
              <button 
                onClick={() => setLogoutModalOpen(true)}
                className="text-sm text-gray-400 hover:text-white transition-colors"
              >
                Sign out
              </button>
            </div>
          </div>
        </div>
      </nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="mb-12">
            <h1 className="text-3xl font-bold mb-2">Document Management</h1>
            <p className="text-gray-400">Upload and manage your legal documents securely.</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-1">
                <div className="bg-gray-900/50 border border-gray-800 rounded-2xl p-6 sticky top-24">
                    <h2 className="text-xl font-semibold mb-4">Upload New</h2>
                    <FileUpload onUploadSuccess={fetchDocuments} />
                </div>
            </div>

            <div className="lg:col-span-2">
                <h2 className="text-xl font-semibold mb-6">Your Documents</h2>
                <div className="grid gap-4">
                    {documents.map((doc) => (
                        <motion.div 
                            key={doc.id}
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            className="bg-gray-900/30 border border-gray-800 rounded-xl p-4 flex items-center justify-between hover:border-gray-700 transition-colors group"
                        >
                            <div className="flex items-center gap-4 min-w-0">
                                <div className="w-10 h-10 rounded-lg bg-gray-800 flex items-center justify-center text-gray-400">
                                    <FileText className="w-5 h-5" />
                                </div>
                                <div className="min-w-0">
                                    <h3 
                                        className="font-medium text-gray-200 truncate cursor-pointer hover:text-white"
                                        onClick={() => handleDownload(doc.id, doc.title)}
                                        title={doc.title}
                                    >
                                        {doc.title}
                                    </h3>
                                    <p className="text-xs text-gray-500">{new Date(doc.created_at).toLocaleDateString()}</p>
                                </div>
                            </div>

                            <div className="flex items-center gap-3">
                                {/* Status Badges */}
                                <div className="flex flex-col items-end gap-1">
                                    <div className="flex items-center gap-2">
                                        <span className="text-xs text-gray-500 uppercase tracking-wider">Status:</span>
                                        {doc.ocr_status === 'processing' ? (
                                             <div className="flex items-center gap-1 text-blue-400">
                                                 <div className="w-3 h-3 border-2 border-blue-400 border-t-transparent rounded-full animate-spin"></div>
                                                 <span className="text-xs">Processing</span>
                                             </div>
                                        ) : doc.ocr_status === 'completed' ? (
                                            <span className="text-xs text-green-400">Ready</span>
                                        ) : (
                                            <div className="flex flex-col items-end">
                                                <span className="text-xs text-red-400 font-bold">Failed</span>
                                                <span className="text-[10px] text-red-500/80">{doc.extracted_text?.includes("SCANNED") ? "Scanned PDF Detected" : "Parsing Error"}</span>
                                            </div>
                                        )}
                                    </div>
                                </div>

                                {/* Actions */}
                                <div className="flex items-center gap-1">
                                    {doc.ocr_status === 'completed' && (
                                        <button 
                                            onClick={() => router.push('/chat')}
                                            className="p-2 hover:bg-gray-800 rounded-lg text-gray-400 hover:text-blue-400 transition-colors"
                                            title="Chat"
                                        >
                                            <MessageCircle className="w-4 h-4" />
                                        </button>
                                    )}
                                    <button 
                                        onClick={() => openRenameModal(doc.id, doc.title)}
                                        className="p-2 hover:bg-gray-800 rounded-lg text-gray-400 hover:text-yellow-400 transition-colors"
                                        title="Rename"
                                    >
                                        <Edit3 className="w-4 h-4" />
                                    </button>
                                    <button 
                                        onClick={() => handleDownload(doc.id, doc.title)}
                                        className="p-2 hover:bg-gray-800 rounded-lg text-gray-400 hover:text-white transition-colors"
                                        title="Download"
                                    >
                                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                                        </svg>
                                    </button>
                                     <button 
                                        onClick={() => confirmDelete(doc.id)}
                                        className="p-2 hover:bg-gray-800 rounded-lg text-gray-400 hover:text-red-500 transition-colors"
                                        title="Delete"
                                    >
                                        <Trash2 className="w-4 h-4" />
                                    </button>
                                </div>
                            </div>
                        </motion.div>
                    ))}

                    {documents.length === 0 && (
                        <div className="text-center py-12 border-2 border-dashed border-gray-800 rounded-xl bg-gray-900/20">
                            <p className="text-gray-500">No documents yet. Upload one to get started.</p>
                        </div>
                    )}
                </div>
            </div>
        </div>
      </main>

      {/* Floating Chat Button */}
      <motion.button
        whileHover={{ scale: 1.1 }}
        whileTap={{ scale: 0.9 }}
        onClick={() => router.push('/chat')}
        className="fixed bottom-8 right-8 w-16 h-16 bg-gradient-to-r from-blue-600 to-purple-600 rounded-full flex items-center justify-center shadow-2xl hover:shadow-blue-500/50 transition-all z-50 group"
      >
        <MessageCircle className="w-8 h-8 text-white" />
        <span className="absolute right-full mr-4 bg-gray-800 text-white px-3 py-1 rounded-lg text-sm opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap">
            Chat with AI Assistant
        </span>
      </motion.button>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={deleteModalOpen}
        onClose={() => setDeleteModalOpen(false)}
        title="Delete Document"
        actions={
          <>
            <button
              onClick={() => setDeleteModalOpen(false)}
              className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleDelete}
              className="px-4 py-2 bg-red-600 hover:bg-red-500 text-white rounded-lg transition-colors"
            >
              Delete
            </button>
          </>
        }
      >
        <p className="text-gray-400">Are you sure you want to delete this document? This action cannot be undone.</p>
      </Modal>

      {/* Rename Modal */}
      <Modal
        isOpen={renameModalOpen}
        onClose={() => setRenameModalOpen(false)}
        title="Rename Document"
        actions={
          <>
            <button
              onClick={() => setRenameModalOpen(false)}
              className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleRename}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg transition-colors"
            >
              Rename
            </button>
          </>
        }
      >
        <input
          type="text"
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          placeholder="Enter new title"
          className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-blue-500"
          onKeyDown={(e) => e.key === 'Enter' && handleRename()}
        />
      </Modal>

      {/* Logout Confirmation Modal */}
      <Modal
        isOpen={logoutModalOpen}
        onClose={() => setLogoutModalOpen(false)}
        title="Sign Out"
        actions={
          <>
            <button
              onClick={() => setLogoutModalOpen(false)}
              className="px-4 py-2 bg-gray-800 hover:bg-gray-700 text-gray-300 rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={() => {
                setLogoutModalOpen(false);
                logout();
              }}
              className="px-4 py-2 bg-red-600 hover:bg-red-500 text-white rounded-lg transition-colors"
            >
              Sign Out
            </button>
          </>
        }
      >
        <p className="text-gray-400">Are you sure you want to sign out?</p>
      </Modal>
    </div>
  );
}
