import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import fitz  # PyMuPDF
import pyttsx3
import threading
import os
import re
from pathlib import Path
import time

class PDFAudiobookConverter:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF to Audiobook Converter")
        self.root.geometry("800x700")
        self.root.configure(bg='#f0f0f0')
        
        # Initialize TTS engine
        self.tts_engine = pyttsx3.init()
        self.is_speaking = False
        self.is_paused = False
        self.current_text = ""
        self.pdf_path = ""
        self.extracted_text = ""
        
        # Configure TTS engine defaults
        self.tts_engine.setProperty('rate', 150)
        self.tts_engine.setProperty('volume', 0.8)
        
        self.setup_ui()
        self.update_voice_list()
    
    def setup_ui(self):
        # Main title
        title_frame = tk.Frame(self.root, bg='#2c3e50', height=60)
        title_frame.pack(fill='x', pady=(0, 10))
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(
            title_frame, 
            text="📚 PDF to Audiobook Converter",
            font=('Arial', 18, 'bold'),
            fg='white',
            bg='#2c3e50'
        )
        title_label.pack(expand=True)
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=5)
        
        # Tab 1: File & Text
        self.file_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.file_frame, text="📄 File & Text")
        
        # Tab 2: Audio Controls
        self.audio_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.audio_frame, text="🔊 Audio Controls")
        
        # Tab 3: Settings
        self.settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.settings_frame, text="⚙️ Settings")
        
        self.setup_file_tab()
        self.setup_audio_tab()
        self.setup_settings_tab()
    
    def setup_file_tab(self):
        # File selection section
        file_section = tk.LabelFrame(self.file_frame, text="PDF File Selection", 
                                   font=('Arial', 10, 'bold'), padx=10, pady=10)
        file_section.pack(fill='x', padx=10, pady=10)
        
        file_button_frame = tk.Frame(file_section)
        file_button_frame.pack(fill='x')
        
        tk.Button(
            file_button_frame,
            text="📁 Select PDF File",
            command=self.select_pdf,
            bg='#3498db',
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=20,
            pady=5
        ).pack(side='left')
        
        self.file_label = tk.Label(file_button_frame, text="No file selected", 
                                 fg='#7f8c8d', font=('Arial', 9))
        self.file_label.pack(side='left', padx=(10, 0))
        
        # Progress bar
        self.progress = ttk.Progressbar(file_section, mode='indeterminate')
        self.progress.pack(fill='x', pady=(10, 0))
        
        # Text display section
        text_section = tk.LabelFrame(self.file_frame, text="Extracted Text Preview", 
                                   font=('Arial', 10, 'bold'), padx=10, pady=10)
        text_section.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Text widget with scrollbar
        text_frame = tk.Frame(text_section)
        text_frame.pack(fill='both', expand=True)
        
        self.text_display = scrolledtext.ScrolledText(
            text_frame,
            wrap=tk.WORD,
            font=('Arial', 9),
            bg='#ffffff',
            fg='#2c3e50',
            height=15
        )
        self.text_display.pack(fill='both', expand=True)
        
        # Text cleaning options
        clean_frame = tk.Frame(text_section)
        clean_frame.pack(fill='x', pady=(5, 0))
        
        tk.Button(
            clean_frame,
            text="🧹 Clean Text",
            command=self.clean_text,
            bg='#e67e22',
            fg='white',
            font=('Arial', 9),
            padx=15
        ).pack(side='left')
        
        tk.Button(
            clean_frame,
            text="💾 Save Text",
            command=self.save_text,
            bg='#27ae60',
            fg='white',
            font=('Arial', 9),
            padx=15
        ).pack(side='left', padx=(10, 0))
    
    def setup_audio_tab(self):
        # Playback controls
        control_section = tk.LabelFrame(self.audio_frame, text="Playback Controls", 
                                      font=('Arial', 10, 'bold'), padx=10, pady=10)
        control_section.pack(fill='x', padx=10, pady=10)
        
        button_frame = tk.Frame(control_section)
        button_frame.pack()
        
        self.play_button = tk.Button(
            button_frame,
            text="▶️ Play",
            command=self.play_audio,
            bg='#27ae60',
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=20,
            pady=8
        )
        self.play_button.grid(row=0, column=0, padx=5)
        
        self.pause_button = tk.Button(
            button_frame,
            text="⏸️ Pause",
            command=self.pause_audio,
            bg='#f39c12',
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=20,
            pady=8,
            state='disabled'
        )
        self.pause_button.grid(row=0, column=1, padx=5)
        
        self.stop_button = tk.Button(
            button_frame,
            text="⏹️ Stop",
            command=self.stop_audio,
            bg='#e74c3c',
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=20,
            pady=8,
            state='disabled'
        )
        self.stop_button.grid(row=0, column=2, padx=5)
        
        # Status display
        status_frame = tk.Frame(control_section)
        status_frame.pack(fill='x', pady=(10, 0))
        
        tk.Label(status_frame, text="Status:", font=('Arial', 9, 'bold')).pack(side='left')
        self.status_label = tk.Label(status_frame, text="Ready", fg='#27ae60', font=('Arial', 9))
        self.status_label.pack(side='left', padx=(5, 0))
        
        # Export section
        export_section = tk.LabelFrame(self.audio_frame, text="Export Audio", 
                                     font=('Arial', 10, 'bold'), padx=10, pady=10)
        export_section.pack(fill='x', padx=10, pady=10)
        
        export_frame = tk.Frame(export_section)
        export_frame.pack(fill='x')
        
        tk.Button(
            export_frame,
            text="💾 Export to WAV",
            command=self.export_to_wav,
            bg='#8e44ad',
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=20,
            pady=5
        ).pack(side='left')
        
        self.export_status = tk.Label(export_frame, text="", fg='#7f8c8d', font=('Arial', 9))
        self.export_status.pack(side='left', padx=(10, 0))
        
        # Current chapter/section info
        info_section = tk.LabelFrame(self.audio_frame, text="Current Audio Info", 
                                   font=('Arial', 10, 'bold'), padx=10, pady=10)
        info_section.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.info_text = scrolledtext.ScrolledText(
            info_section,
            height=8,
            font=('Arial', 9),
            bg='#ecf0f1',
            fg='#2c3e50'
        )
        self.info_text.pack(fill='both', expand=True)
    
    def setup_settings_tab(self):
        # Voice settings
        voice_section = tk.LabelFrame(self.settings_frame, text="Voice Settings", 
                                    font=('Arial', 10, 'bold'), padx=10, pady=10)
        voice_section.pack(fill='x', padx=10, pady=10)
        
        # Voice selection
        voice_frame = tk.Frame(voice_section)
        voice_frame.pack(fill='x', pady=5)
        tk.Label(voice_frame, text="Voice:", font=('Arial', 9, 'bold')).pack(side='left')
        self.voice_combo = ttk.Combobox(voice_frame, state="readonly", width=30)
        self.voice_combo.pack(side='left', padx=(10, 0))
        self.voice_combo.bind('<<ComboboxSelected>>', self.change_voice)
        
        # Speed control
        speed_frame = tk.Frame(voice_section)
        speed_frame.pack(fill='x', pady=5)
        tk.Label(speed_frame, text="Speed:", font=('Arial', 9, 'bold')).pack(side='left')
        self.speed_var = tk.DoubleVar(value=150)
        self.speed_scale = tk.Scale(
            speed_frame,
            from_=50,
            to=300,
            orient='horizontal',
            variable=self.speed_var,
            command=self.update_speed,
            length=200
        )
        self.speed_scale.pack(side='left', padx=(10, 0))
        self.speed_label = tk.Label(speed_frame, text="150 WPM", font=('Arial', 9))
        self.speed_label.pack(side='left', padx=(10, 0))
        
        # Volume control
        volume_frame = tk.Frame(voice_section)
        volume_frame.pack(fill='x', pady=5)
        tk.Label(volume_frame, text="Volume:", font=('Arial', 9, 'bold')).pack(side='left')
        self.volume_var = tk.DoubleVar(value=0.8)
        self.volume_scale = tk.Scale(
            volume_frame,
            from_=0.1,
            to=1.0,
            orient='horizontal',
            variable=self.volume_var,
            command=self.update_volume,
            resolution=0.1,
            length=200
        )
        self.volume_scale.pack(side='left', padx=(10, 0))
        self.volume_label = tk.Label(volume_frame, text="80%", font=('Arial', 9))
        self.volume_label.pack(side='left', padx=(10, 0))
        
        # Test voice
        tk.Button(
            voice_section,
            text="🎤 Test Voice",
            command=self.test_voice,
            bg='#3498db',
            fg='white',
            font=('Arial', 9),
            padx=15,
            pady=5
        ).pack(pady=10)
        
        # Text processing settings
        processing_section = tk.LabelFrame(self.settings_frame, text="Text Processing", 
                                         font=('Arial', 10, 'bold'), padx=10, pady=10)
        processing_section.pack(fill='x', padx=10, pady=10)
        
        self.remove_headers = tk.BooleanVar(value=True)
        tk.Checkbutton(processing_section, text="Remove headers/footers", 
                      variable=self.remove_headers).pack(anchor='w')
        
        self.remove_extra_spaces = tk.BooleanVar(value=True)
        tk.Checkbutton(processing_section, text="Remove extra spaces", 
                      variable=self.remove_extra_spaces).pack(anchor='w')
        
        self.remove_hyphens = tk.BooleanVar(value=True)
        tk.Checkbutton(processing_section, text="Fix line-break hyphens", 
                      variable=self.remove_hyphens).pack(anchor='w')
    
    def select_pdf(self):
        file_path = filedialog.askopenfilename(
            title="Select PDF File",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        
        if file_path:
            self.pdf_path = file_path
            self.file_label.config(text=os.path.basename(file_path), fg='#27ae60')
            self.extract_text_from_pdf()
    
    def extract_text_from_pdf(self):
        if not self.pdf_path:
            return
        
        def extract():
            try:
                self.progress.start()
                self.status_label.config(text="Extracting text...", fg='#f39c12')
                
                doc = fitz.open(self.pdf_path)
                text_content = []
                
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    text = page.get_text()
                    
                    if text.strip():  # Only add non-empty pages
                        text_content.append(f"--- Page {page_num + 1} ---\n{text}\n")
                
                doc.close()
                
                self.extracted_text = "\n".join(text_content)
                self.text_display.delete(1.0, tk.END)
                self.text_display.insert(1.0, self.extracted_text)
                
                self.progress.stop()
                self.status_label.config(text="Text extracted successfully", fg='#27ae60')
                
                # Update info
                word_count = len(self.extracted_text.split())
                pages = len(text_content)
                self.info_text.delete(1.0, tk.END)
                self.info_text.insert(1.0, f"Document Info:\n")
                self.info_text.insert(tk.END, f"- File: {os.path.basename(self.pdf_path)}\n")
                self.info_text.insert(tk.END, f"- Pages: {pages}\n")
                self.info_text.insert(tk.END, f"- Words: {word_count:,}\n")
                self.info_text.insert(tk.END, f"- Estimated reading time: {word_count // 200} minutes\n")
                
            except Exception as e:
                self.progress.stop()
                self.status_label.config(text="Error extracting text", fg='#e74c3c')
                messagebox.showerror("Error", f"Failed to extract text from PDF:\n{str(e)}")
        
        threading.Thread(target=extract, daemon=True).start()
    
    def clean_text(self):
        text = self.text_display.get(1.0, tk.END)
        
        if self.remove_headers.get():
            # Remove common header/footer patterns
            text = re.sub(r'--- Page \d+ ---\n', '', text)
        
        if self.remove_extra_spaces.get():
            # Remove extra whitespace
            text = re.sub(r'\s+', ' ', text)
            text = re.sub(r'\n\s*\n', '\n\n', text)
        
        if self.remove_hyphens.get():
            # Fix hyphenated words at line breaks
            text = re.sub(r'-\s*\n\s*', '', text)
        
        # Clean up common PDF artifacts
        text = re.sub(r'\x0c', '', text)  # Remove form feed characters
        text = text.strip()
        
        self.text_display.delete(1.0, tk.END)
        self.text_display.insert(1.0, text)
        self.extracted_text = text
        
        messagebox.showinfo("Success", "Text cleaned successfully!")
    
    def save_text(self):
        if not self.extracted_text:
            messagebox.showwarning("Warning", "No text to save!")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as file:
                    file.write(self.text_display.get(1.0, tk.END))
                messagebox.showinfo("Success", f"Text saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save text:\n{str(e)}")
    
    def update_voice_list(self):
        voices = self.tts_engine.getProperty('voices')
        voice_names = []
        for voice in voices:
            name = voice.name if hasattr(voice, 'name') else str(voice.id)
            voice_names.append(name)
        
        self.voice_combo['values'] = voice_names
        if voice_names:
            self.voice_combo.current(0)
    
    def change_voice(self, event=None):
        voices = self.tts_engine.getProperty('voices')
        selected_index = self.voice_combo.current()
        if 0 <= selected_index < len(voices):
            self.tts_engine.setProperty('voice', voices[selected_index].id)
    
    def update_speed(self, value):
        speed = int(float(value))
        self.tts_engine.setProperty('rate', speed)
        self.speed_label.config(text=f"{speed} WPM")
    
    def update_volume(self, value):
        volume = float(value)
        self.tts_engine.setProperty('volume', volume)
        self.volume_label.config(text=f"{int(volume * 100)}%")
    
    def test_voice(self):
        if not self.is_speaking:
            test_text = "Hello! This is a test of the text-to-speech voice. How does it sound?"
            threading.Thread(target=lambda: self.tts_engine.say(test_text) or self.tts_engine.runAndWait(), daemon=True).start()
    
    def play_audio(self):
        text = self.text_display.get(1.0, tk.END).strip()
        if not text:
            messagebox.showwarning("Warning", "No text to convert to speech!")
            return
        
        if self.is_paused:
            # Resume playback (this is a simplified implementation)
            self.is_paused = False
            self.status_label.config(text="Resuming...", fg='#27ae60')
            self.play_button.config(state='disabled')
            self.pause_button.config(state='normal')
            self.stop_button.config(state='normal')
        else:
            self.current_text = text
            self.is_speaking = True
            self.is_paused = False
            
            self.play_button.config(state='disabled')
            self.pause_button.config(state='normal')
            self.stop_button.config(state='normal')
            self.status_label.config(text="Playing...", fg='#27ae60')
            
            def speak():
                try:
                    self.tts_engine.say(self.current_text)
                    self.tts_engine.runAndWait()
                    if self.is_speaking:  # Only update if not stopped manually
                        self.root.after(0, self.on_speech_finished)
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror("Error", f"Speech error:\n{str(e)}"))
            
            threading.Thread(target=speak, daemon=True).start()
    
    def pause_audio(self):
        self.tts_engine.stop()
        self.is_paused = True
        self.is_speaking = False
        
        self.play_button.config(state='normal', text="▶️ Resume")
        self.pause_button.config(state='disabled')
        self.status_label.config(text="Paused", fg='#f39c12')
    
    def stop_audio(self):
        self.tts_engine.stop()
        self.is_speaking = False
        self.is_paused = False
        
        self.play_button.config(state='normal', text="▶️ Play")
        self.pause_button.config(state='disabled')
        self.stop_button.config(state='disabled')
        self.status_label.config(text="Stopped", fg='#e74c3c')
    
    def on_speech_finished(self):
        self.is_speaking = False
        self.is_paused = False
        
        self.play_button.config(state='normal', text="▶️ Play")
        self.pause_button.config(state='disabled')
        self.stop_button.config(state='disabled')
        self.status_label.config(text="Finished", fg='#27ae60')
    
    def export_to_wav(self):
        text = self.text_display.get(1.0, tk.END).strip()
        if not text:
            messagebox.showwarning("Warning", "No text to convert to audio!")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".wav",
            filetypes=[("WAV files", "*.wav"), ("All files", "*.*")]
        )
        
        if file_path:
            def export():
                try:
                    self.export_status.config(text="Exporting...", fg='#f39c12')
                    
                    # Save current settings
                    original_output = None
                    
                    # Set output to file
                    self.tts_engine.save_to_file(text, file_path)
                    self.tts_engine.runAndWait()
                    
                    self.export_status.config(text="Exported successfully!", fg='#27ae60')
                    messagebox.showinfo("Success", f"Audio exported to {file_path}")
                    
                except Exception as e:
                    self.export_status.config(text="Export failed", fg='#e74c3c')
                    messagebox.showerror("Error", f"Failed to export audio:\n{str(e)}")
            
            threading.Thread(target=export, daemon=True).start()

def main():
    # Check if required libraries are available
    try:
        import fitz
        import pyttsx3
    except ImportError as e:
        tk.messagebox.showerror("Missing Dependencies", 
                               f"Required library not found: {e}\n\n"
                               "Please install with:\n"
                               "pip install PyMuPDF pyttsx3")
        return
    
    root = tk.Tk()
    app = PDFAudiobookConverter(root)
    
    # Center window on screen
    root.update_idletasks()
    x = (root.winfo_screenwidth() // 2) - (root.winfo_width() // 2)
    y = (root.winfo_screenheight() // 2) - (root.winfo_height() // 2)
    root.geometry(f"+{x}+{y}")
    
    root.mainloop()

if __name__ == "__main__":
    main()