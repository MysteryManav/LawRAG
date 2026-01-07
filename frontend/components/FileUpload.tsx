'use client';

import React, { useState, useRef } from 'react';
import { Upload, X, CheckCircle, AlertCircle } from 'lucide-react';
import api from '@/lib/api';
import { motion, AnimatePresence } from 'framer-motion';

interface FileUploadProps {
  onUploadSuccess: () => void;
}

export default function FileUpload({ onUploadSuccess }: FileUploadProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFile(e.dataTransfer.files[0]);
      setError(null);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setError(null);
    }
  };

  const handleUpload = async () => {
    if (!file) return;

    setUploading(true);
    setError(null);
    
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await api.post('/api/v1/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      
      // Check if processing failed
      if (response.data.ocr_status === 'failed') {
        setError(`Processing failed: ${response.data.extracted_text || 'Unknown error'}`);
      } else {
        setFile(null);
        onUploadSuccess();
      }
    } catch (err: any) {
      console.error(err);
      const detail = err?.response?.data?.detail || "Upload failed. Please try again.";
      setError(detail);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="w-full max-w-2xl mx-auto mb-8">
      <AnimatePresence>
        {error && (
          <motion.div 
            initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
            className="mb-4 p-3 bg-red-500/10 border border-red-500/20 text-red-400 rounded-lg flex items-center"
          >
            <AlertCircle className="w-5 h-5 mr-2" /> {error}
          </motion.div>
        )}
      </AnimatePresence>

      <div 
        className={`relative border-2 border-dashed rounded-xl p-8 text-center transition-all ${
          isDragging ? 'border-blue-500 bg-blue-500/10' : 'border-gray-700 bg-gray-800/30'
        } ${file ? 'border-green-500/50' : ''}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <input 
          type="file" 
          ref={fileInputRef} 
          onChange={handleFileSelect} 
          className="hidden" 
          accept=".pdf,.docx,.txt"
        />

        {!file ? (
          <div className="flex flex-col items-center cursor-pointer" onClick={() => fileInputRef.current?.click()}>
            <div className="h-16 w-16 bg-gray-800 rounded-full flex items-center justify-center mb-4 text-gray-400 group-hover:text-white transition-colors">
               <Upload className="w-8 h-8" />
            </div>
            <h3 className="text-lg font-medium text-white mb-1">Upload your documents</h3>
            <p className="text-sm text-gray-400">Drag and drop or click to browse</p>
            <p className="text-xs text-gray-500 mt-2">PDF, DOCX, TXT supported</p>
          </div>
        ) : (
          <div className="flex flex-col items-center">
             <div className="h-16 w-16 bg-green-500/20 text-green-400 rounded-full flex items-center justify-center mb-4">
               <CheckCircle className="w-8 h-8" />
            </div>
            <h3 className="text-lg font-medium text-white mb-1">{file.name}</h3>
            <p className="text-sm text-gray-400 mb-4">{(file.size / 1024 / 1024).toFixed(2)} MB</p>
            
            <div className="flex gap-4">
              <button 
                onClick={() => setFile(null)}
                className="px-4 py-2 text-gray-400 hover:text-white transition-colors"
                disabled={uploading}
              >
                Remove
              </button>
              <button 
                onClick={handleUpload}
                disabled={uploading}
                className="px-6 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg font-medium disabled:opacity-50 disabled:cursor-not-allowed flex items-center"
              >
                {uploading ? (
                 <>
                   <div className="animate-spin h-4 w-4 border-2 border-white border-t-transparent rounded-full mr-2"></div>
                   Processing...
                 </>
                ) : 'Upload & Process'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
