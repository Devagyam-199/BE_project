import React from 'react';
import { Upload, Info, CheckCircle2, FileText, Image as ImageIcon } from 'lucide-react';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

/**
 * Utility for merging tailwind classes safely
 */
function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

type UploadStatus = 'idle' | 'uploading' | 'success' | 'error';

interface UploadTask {
  id: string;
  file: File;
  status: UploadStatus;
  backendId?: string;
  errorMessage?: string;
}

const formatSize = (bytes: number) => {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

export const UploadInvoices: React.FC = () => {
  const [tasks, setTasks] = React.useState<UploadTask[]>([]);
  const [isDragging, setIsDragging] = React.useState(false);
  const fileInputRef = React.useRef<HTMLInputElement>(null);

  const processUpload = async (taskId: string, file: File) => {
    const formData = new FormData();
    formData.append('files', file);

    try {
      const response = await fetch('http://127.0.0.1:8000/api/invoices/upload', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`Upload failed with status: ${response.status}`);
      }

      const data = await response.json();
      
      const invoiceData = Array.isArray(data) ? data[0] : data;
      
      setTasks(prev => prev.map(task => 
        task.id === taskId 
          ? { ...task, status: 'success', backendId: invoiceData?.id || invoiceData?.invoice_id } 
          : task
      ));
    } catch (error) {
      console.error('Upload error:', error);
      setTasks(prev => prev.map(task => 
        task.id === taskId 
          ? { ...task, status: 'error', errorMessage: error instanceof Error ? error.message : 'Unknown error' } 
          : task
      ));
    }
  };

  const handleFiles = (files: File[]) => {
    // Basic validation
    const validFiles = files.filter(file => {
      const isValidType = ['.pdf', '.png', '.jpg', '.jpeg'].some(ext => 
        file.name.toLowerCase().endsWith(ext)
      );
      const isValidSize = file.size <= 10 * 1024 * 1024; // 10MB limit
      return isValidType && isValidSize;
    });

    if (validFiles.length > 0) {
      const newTasks: UploadTask[] = validFiles.map(file => ({
        id: Math.random().toString(36).substring(7),
        file,
        status: 'uploading'
      }));

      setTasks(prev => [...newTasks, ...prev]);

      newTasks.forEach(task => {
        processUpload(task.id, task.file);
      });
    }
  };

  const onDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const onDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFiles(Array.from(e.dataTransfer.files));
    }
  };

  const onFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      handleFiles(Array.from(e.target.files));
    }
  };

  const triggerFileInput = () => {
    fileInputRef.current?.click();
  };

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
        <header className="mb-8">
            <nav className="flex text-label-mono font-label-mono text-secondary mb-2 uppercase tracking-widest" aria-label="Breadcrumb">
                <span className="hover:text-primary cursor-pointer transition-colors">Ingestion Pipeline</span>
                <span className="mx-2 text-outline-variant" aria-hidden="true">/</span>
                <span className="text-primary font-bold">New Batch</span>
            </nav>
            <p className="font-body-md text-body-md text-on-surface-variant">Automated GST extraction and institutional reconciliation.</p>
        </header>

        <div className="grid grid-cols-12 gap-6">
            <main className="col-span-12 lg:col-span-8">
                <div 
                    onDragOver={onDragOver}
                    onDragLeave={onDragLeave}
                    onDrop={onDrop}
                    onClick={triggerFileInput}
                    className={cn(
                        "upload-zone relative flex flex-col items-center justify-center min-h-[400px] bg-surface-container-lowest border-2 border-dashed transition-all duration-300 p-12 text-center group cursor-pointer shadow-sm rounded-xl",
                        isDragging 
                            ? "border-primary bg-primary-fixed/30 scale-[1.01]" 
                            : "border-outline-variant hover:border-primary hover:bg-surface-container-low"
                    )}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => e.key === 'Enter' && triggerFileInput()}
                    aria-label="Upload GST invoices"
                >
                    <div className="w-20 h-20 bg-primary-fixed rounded-full flex items-center justify-center mb-6 group-hover:scale-110 transition-transform duration-300">
                        <Upload className="w-10 h-10 text-primary" />
                    </div>
                    <h2 className="font-headline-md text-headline-md text-on-surface mb-2">Drag and drop GST invoices here</h2>
                    <p className="font-body-md text-body-md text-on-surface-variant mb-8">
                        or <span className="text-primary font-semibold underline">click to browse</span> your local files
                    </p>
                    <div className="flex gap-4">
                        <div className="flex items-center gap-2 px-4 py-2 bg-surface-container-high rounded-lg font-label-mono text-label-mono text-secondary">
                            <FileText className="w-4 h-4" /> PDF
                        </div>
                        <div className="flex items-center gap-2 px-4 py-2 bg-surface-container-high rounded-lg font-label-mono text-label-mono text-secondary">
                            <ImageIcon className="w-4 h-4" /> PNG / JPEG
                        </div>
                    </div>
                    <input 
                        ref={fileInputRef}
                        id="invoice-upload"
                        accept=".pdf,.png,.jpg,.jpeg" 
                        className="sr-only" 
                        multiple 
                        type="file" 
                        onChange={onFileInputChange}
                    />
                </div>
            </main>

            <aside className="col-span-12 lg:col-span-4 flex flex-col gap-6">
                <section className="bg-surface-container-lowest p-6 rounded-xl border border-outline-variant shadow-sm h-full" aria-labelledby="guidelines-title">
                    <h3 id="guidelines-title" className="font-label-sm text-label-sm mb-4 flex items-center gap-2 text-on-surface font-bold uppercase tracking-wider">
                        <Info className="w-5 h-5 text-secondary" /> Upload Guidelines
                    </h3>
                    <ul className="space-y-4">
                        <li className="flex gap-3">
                            <CheckCircle2 className="w-5 h-5 text-secondary shrink-0" />
                            <p className="font-body-sm text-body-sm text-on-surface-variant">Ensure GST numbers are clearly visible for OCR accuracy.</p>
                        </li>
                        <li className="flex gap-3">
                            <CheckCircle2 className="w-5 h-5 text-secondary shrink-0" />
                            <p className="font-body-sm text-body-sm text-on-surface-variant">Batch uploads support up to 10 files at once.</p>
                        </li>
                        <li className="flex gap-3">
                            <CheckCircle2 className="w-5 h-5 text-secondary shrink-0" />
                            <p className="font-body-sm text-body-sm text-on-surface-variant">PDF files should not be password protected.</p>
                        </li>
                    </ul>
                </section>
            </aside>

            <section className="col-span-12" aria-labelledby="recent-uploads-title">
                <div className="bg-surface-container-lowest rounded-xl border border-outline-variant shadow-sm overflow-hidden">
                    <div className="px-6 py-5 border-b border-outline-variant flex justify-between items-center">
                        <h3 id="recent-uploads-title" className="font-label-sm text-label-sm text-on-surface font-bold uppercase tracking-wider">Recent Uploads</h3>
                        <button className="font-label-mono text-label-mono text-secondary hover:text-on-secondary-container hover:underline uppercase transition-colors">View All Activity</button>
                    </div>
                    <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse">
                            <thead>
                                <tr className="bg-surface-container-low">
                                    <th className="px-8 py-4 font-label-mono text-label-mono text-outline uppercase tracking-wider w-1/2">File Name</th>
                                    <th className="px-8 py-4 font-label-mono text-label-mono text-outline uppercase tracking-wider w-1/4">Size</th>
                                    <th className="px-8 py-4 font-label-mono text-label-mono text-outline uppercase tracking-wider text-center w-1/4">Status</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-outline-variant">
                                {tasks.length === 0 ? (
                                    <tr>
                                        <td colSpan={3} className="px-8 py-10 text-center font-body-md text-on-surface-variant italic">
                                            No recent uploads in this session.
                                        </td>
                                    </tr>
                                ) : (
                                    tasks.map((task) => (
                                        <tr key={task.id} className="hover:bg-surface-container-low transition-colors">
                                            <td className="px-8 py-5">
                                                <div className="flex items-center gap-3">
                                                    {task.file.name.toLowerCase().endsWith('.pdf') ? (
                                                        <FileText className="w-5 h-5 text-secondary" />
                                                    ) : (
                                                        <ImageIcon className="w-5 h-5 text-secondary" />
                                                    )}
                                                    <span className="font-body-md text-body-md font-medium text-on-surface">{task.file.name}</span>
                                                </div>
                                            </td>
                                            <td className="px-8 py-5 font-space-mono text-label-mono text-secondary">{formatSize(task.file.size)}</td>
                                            <td className="px-8 py-5 text-center">
                                                {task.status === 'uploading' && (
                                                    <span className="px-3 py-1 rounded-full bg-primary-container text-on-primary-container font-label-mono text-[10px] uppercase border border-outline-variant animate-pulse">Uploading...</span>
                                                )}
                                                {task.status === 'success' && (
                                                    <span className="px-3 py-1 rounded-full bg-secondary-container text-on-secondary-container font-label-mono text-[10px] uppercase border border-secondary/20">Success</span>
                                                )}
                                                {task.status === 'error' && (
                                                    <span className="px-3 py-1 rounded-full bg-error-container text-on-error-container font-label-mono text-[10px] uppercase border border-error/20" title={task.errorMessage}>Error</span>
                                                )}
                                                {task.status === 'idle' && (
                                                    <span className="px-3 py-1 rounded-full bg-surface-container-high text-on-surface-variant font-label-mono text-[10px] uppercase border border-outline-variant">Idle</span>
                                                )}
                                            </td>
                                        </tr>
                                    ))
                                )}
                            </tbody>
                        </table>
                    </div>
                </div>
            </section>
        </div>
    </div>
  );
};
