import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image
import numpy as np
import os
import threading
from lut_generator import extract_palette, generate_lut, preview_lut

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class LUTGeneratorApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("LUT Generator")
        self.geometry("1000x600")
        
        self.image_path = None
        self.trial_image_path = None
        self.palette = None
        
        # Title
        self.title_label = ctk.CTkLabel(self, text="LUT Generator", font=ctk.CTkFont(size=22, weight="bold"))
        self.title_label.pack(pady=(20, 10))
        
        # Main Layout Frame
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.pack(pady=10, expand=True, fill="both")
        
        # -- LEFT PANEL (Reference) --
        self.left_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.left_frame.pack(side="left", expand=True, fill="both", padx=20)
        
        self.load_btn = ctk.CTkButton(self.left_frame, text="Load Reference Image", command=self.load_image, height=40)
        self.load_btn.pack(pady=10)
        
        self.image_label = ctk.CTkLabel(self.left_frame, text="No reference selected", width=350, height=350, fg_color=("gray75", "gray25"), corner_radius=10)
        self.image_label.pack(pady=10)
        
        self.palette_frame = ctk.CTkFrame(self.left_frame, fg_color="transparent")
        self.palette_frame.pack(pady=10)
        
        # -- RIGHT PANEL (Trial) --
        self.right_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.right_frame.pack(side="left", expand=True, fill="both", padx=20)
        
        self.load_trial_btn = ctk.CTkButton(self.right_frame, text="Load Trial Image", command=self.load_trial_image, height=40)
        self.load_trial_btn.pack(pady=10)
        
        self.trial_label = ctk.CTkLabel(self.right_frame, text="No trial image", width=350, height=350, fg_color=("gray75", "gray25"), corner_radius=10)
        self.trial_label.pack(pady=10)
        
        self.preview_btn = ctk.CTkButton(self.right_frame, text="Preview LUT", command=self.preview_lut_thread, state="disabled", fg_color="#17a2b8", hover_color="#138496", height=40)
        self.preview_btn.pack(pady=10)
        
        # -- BOTTOM PANEL --
        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_frame.pack(pady=(10, 20))
        
        self.generate_btn = ctk.CTkButton(self.bottom_frame, text="Generate .cube LUT", command=self.generate_lut_thread, state="disabled", fg_color="#28a745", hover_color="#218838", height=40, width=200)
        self.generate_btn.pack(pady=5)
        
        self.status_label = ctk.CTkLabel(self.bottom_frame, text="", text_color="gray")
        self.status_label.pack(pady=5)
        
    def load_image(self):
        filetypes = [("Image files", "*.jpg *.jpeg *.png *.bmp *.webp")]
        filepath = filedialog.askopenfilename(title="Select Reference Image", filetypes=filetypes)
        
        if filepath:
            self.image_path = filepath
            self.status_label.configure(text="Extracting palette...")
            self.update()
            
            try:
                # Load image for display
                img = Image.open(filepath)
                # maintain aspect ratio but fit within 300x300
                img.thumbnail((300, 300))
                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(img.width, img.height))
                self.image_label.configure(image=ctk_img, text="")
                
                # Extract palette
                self.palette = extract_palette(filepath)
                self.display_palette(self.palette)
                
                self.generate_btn.configure(state="normal")
                self.status_label.configure(text="Ready to generate LUT.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {e}")
                self.status_label.configure(text="Error loading image.")
                
            if self.trial_image_path:
                self.preview_btn.configure(state="normal")
                
    def load_trial_image(self):
        filetypes = [("Image files", "*.jpg *.jpeg *.png *.bmp *.webp")]
        filepath = filedialog.askopenfilename(title="Select Trial Image", filetypes=filetypes)
        
        if filepath:
            self.trial_image_path = filepath
            try:
                img = Image.open(filepath)
                img.thumbnail((350, 350))
                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(img.width, img.height))
                self.trial_label.configure(image=ctk_img, text="")
                
                if self.image_path:
                    self.preview_btn.configure(state="normal")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load trial image: {e}")
                
    def preview_lut_thread(self):
        if not self.image_path or not self.trial_image_path:
            return
            
        self.status_label.configure(text="Applying LUT to Trial Image... Please wait.")
        self.preview_btn.configure(state="disabled")
        
        thread = threading.Thread(target=self.preview_lut_run)
        thread.start()
        
    def preview_lut_run(self):
        try:
            out_rgb = preview_lut(self.image_path, self.trial_image_path)
            self.after(0, self.preview_success, out_rgb)
        except Exception as e:
            self.after(0, self.preview_error, str(e))
            
    def preview_success(self, out_rgb_array):
        self.status_label.configure(text="Preview generated successfully!")
        self.preview_btn.configure(state="normal")
        
        img = Image.fromarray(out_rgb_array)
        img.thumbnail((350, 350))
        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(img.width, img.height))
        self.trial_label.configure(image=ctk_img, text="")
        
    def preview_error(self, error_msg):
        self.status_label.configure(text="Error generating preview.")
        messagebox.showerror("Error", f"Failed to generate preview: {error_msg}")
        self.preview_btn.configure(state="normal")
                
    def display_palette(self, palette):
        # Clear existing
        for widget in self.palette_frame.winfo_children():
            widget.destroy()
            
        for color in palette:
            hex_color = f"#{color[0]:02x}{color[1]:02x}{color[2]:02x}"
            color_lbl = ctk.CTkLabel(self.palette_frame, text="", width=50, height=50, fg_color=hex_color, corner_radius=5)
            color_lbl.pack(side="left", padx=5)
            
    def generate_lut_thread(self):
        if not self.image_path:
            return
            
        output_path = filedialog.asksaveasfilename(
            title="Save LUT",
            defaultextension=".cube",
            filetypes=[("LUT files", "*.cube")],
            initialfile="generated_lut.cube"
        )
        
        if output_path:
            self.status_label.configure(text="Generating LUT... Please wait.")
            self.generate_btn.configure(state="disabled")
            self.load_btn.configure(state="disabled")
            
            # Run in thread to not freeze UI
            thread = threading.Thread(target=self.generate_lut, args=(output_path,))
            thread.start()
            
    def generate_lut(self, output_path):
        try:
            generate_lut(self.image_path, output_path, size=33)
            self.after(0, self.generate_success, output_path)
        except Exception as e:
            self.after(0, self.generate_error, str(e))
            
    def generate_success(self, output_path):
        self.status_label.configure(text=f"Successfully saved to {os.path.basename(output_path)}!")
        self.generate_btn.configure(state="normal")
        self.load_btn.configure(state="normal")
        
    def generate_error(self, error_msg):
        self.status_label.configure(text="Error generating LUT.")
        messagebox.showerror("Error", f"Failed to generate LUT: {error_msg}")
        self.generate_btn.configure(state="normal")
        self.load_btn.configure(state="normal")

if __name__ == "__main__":
    app = LUTGeneratorApp()
    app.mainloop()
