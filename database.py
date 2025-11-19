import os
import json
import numpy as np
import ipywidgets as widgets
from ipywidgets import interact
import matplotlib.pyplot as plt
from PIL import Image as PILImage

import matplotlib as mpl
mpl.rcParams['toolbar'] = 'None'


PIX={100:146, 20:292, 5:72} #length of pixels equivalent to scale for each magnification

class Image:
    """
    Represents an image with metadata. The image data is loaded lazily.
    """
    
    def __init__(self, path, date=None, description=None, scale=None, magnification=None):
        self.path = path
        self.filename = f"{os.path.basename(os.path.dirname(path))}\\{os.path.splitext(os.path.basename(path))[0]}"
        self.date= date
        self.description = description
        self.scale = int(scale) if scale else scale
        self.magnification = int(magnification) if magnification else magnification
        self.image = None

    def _load_image(self):
        """Loads the image data from the path."""
        if os.path.exists(self.path):
            self.image = PILImage.open(self.path)
        else:
            raise FileNotFoundError(f"Image file not found at {self.path}")

    def show(self, ax=None, info=True):
        """Loads and displays the image."""
        if ax==None:
            fig, (ax1, ax2) = plt.subplots(1, 2, gridspec_kw={'width_ratios': [5, 2]}, figsize=(10, 5))
            fig.canvas.toolbar_visible = False
            fig.tight_layout()

        
        else:
            ax1, ax2=ax

        if self.image is None:
            self._load_image()
        
        if not self.image:
            return
            
        ax1.clear()
        ax1.imshow(self.image)
        ax1.axis('off')
        
        if info:
            ax2.clear()
            d = self.__dict__()
            info_text = '\n'.join([f"{k}: {v}" for k, v in d.items()])
            ax2.axis('off')
            ax2.text(0, 0.5, info_text, fontsize=11, va='center', ha='left', wrap=True)
            
        def calc_rot(dx, dy):
            # Compute angle in degrees (from +x axis), normalized to [-180, 180)
            angle = 180-np.degrees(np.arctan2(dy, dx))
            if angle >= 180:
                angle -= 360
            elif angle < -180:
                angle += 360
                
            if angle > 90:
                angle -= 180
            elif angle < -90:
                angle += 180
            return angle

        points=[]
        def onclick(event):
            if not event.inaxes:
                return

            if event.dblclick:
                x, y = event.xdata, event.ydata
                points.append((x, y))
                ax1.plot(x, y, color='lime', marker='o', markersize=2)
                if len(points)>1:
                    x0, y0 = points[-2]
                    self.dist = np.hypot(x - x0, y - y0)*self.scale/PIX[self.magnification]
                    rot = calc_rot(x - x0, y - y0)
                    # Place the text at the midpoint, centered and anchored so rotation behaves as expected
                    mx, my = (x + x0) / 2-30, (y + y0) / 2-30
                    ax1.text(mx, my, f"${self.dist:.2f}\\,\\mu m$", color='lime',
                             weight='semibold', rotation=rot,
                             ha='center', va='center', rotation_mode='anchor')
                    ax1.plot([x0, x], [y0, y], color='lime', linewidth=1)
                    points.clear()
                    
        # Disconnect all previous event connections before connecting new one
        for cid in plt.get_current_fig_manager().canvas.callbacks.callbacks.get('button_press_event', {}).copy():
            plt.disconnect(cid)
        plt.connect('button_press_event', onclick)

    @classmethod
    def from_dict(cls, data):
        """Creates an Image instance from a dictionary."""
        return cls(
            path=data.get("path"),
            date=data.get("date"),
            description=data.get("description"),
            scale=data.get("scale"),
            magnification=data.get("magnification")
        )
        
    def __dict__(self):
        """Returns a dictionary representation of the image's metadata."""
        return {
            "path": self.path,
            "date": self.date,
            "description": self.description,
            "scale": self.scale,
            "magnification": self.magnification
        }
        
class ImageDataset:
    """
    Represents a collection of Image objects.
    """
    def __init__(self, images=None, directory_path=None):
        self.images = images if images is not None else []
        self.directory_path=directory_path


    def show(self, idx=-1, info=True, skipBad=True): 
        
        
        # add keyword method to show list of plots with certain keyword , keyWord=None
        
        
        
        
        
        
        
        
        fig, (ax1, ax2) = plt.subplots(1, 2, gridspec_kw={'width_ratios': [5, 2]}, figsize=(8, 4))
        fig.canvas.toolbar_visible = False
        fig.tight_layout()
        
        def plot_img(i):
            self.images[i].show((ax1,ax2), info=info)
        
        if idx != -1 and isinstance(idx, int):
            plot_img(idx)
        
        if isinstance(idx, list):
            for i in idx:
                plot_img(i)
            return
        
        if skipBad:
            options=[(f"{m.filename}", i) for i, m in enumerate(self.images) if m.description and 'bad' not in m.description]
        else:
            options=[(f"{m.filename}", i) for i, m in enumerate(self.images)]
            
        interact(plot_img, i=widgets.Dropdown(
            options=options,
            description='Image:',
            value=0 if idx<0 else idx
        ))
        
    def add_image(self, image):
        """Adds an Image to the dataset."""
        if isinstance(image, Image):
            self.images.append(image)
        else:
            raise TypeError("Only Image objects can be added to the dataset.")

    def save_to_json(self, json_path):
        """Saves the dataset metadata to a JSON file."""
        dataset_data = self.__dict__()
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(dataset_data, f, indent=4, ensure_ascii=False)

    @classmethod
    def load_from_json(cls, json_path):
        """Loads a dataset from a JSON file."""
        with open(json_path, 'r', encoding='utf-8') as f:
            dataset_data = json.load(f)
        
        images = [Image.from_dict(data) for data in dataset_data["images"]]
        return cls(images, dataset_data["directory_path"])
    
    @classmethod
    def load_from_directory(cls, directory_path):
        """Loads a dataset from a directory, using sub-folder names as dates."""
        images = []
        if not os.path.isdir(directory_path):
            print(f"Directory not found at {directory_path}")
            return cls(images)

        for date_folder in sorted(os.listdir(directory_path)):
            print(date_folder)
            date_path = os.path.join(directory_path, date_folder)
            if os.path.isdir(date_path):
                for image_file in sorted(os.listdir(date_path)):
                    image_path = os.path.join(date_path, image_file)
                    if os.path.isfile(image_path):
                        # Basic check for image files, can be improved
                        if image_file.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                            images.append(Image(path=image_path, date=date_folder))
        return cls(images, directory_path)

    def update(self):
        """Checks the directory for new images and appends them if not already present."""
        if not self.directory_path or not os.path.isdir(self.directory_path):
            print(f"Directory not found at {self.directory_path}")
            return
        existing_paths = set(img.path for img in self.images)
        new_images = []
        for date_folder in sorted(os.listdir(self.directory_path)):
            date_path = os.path.join(self.directory_path, date_folder)
            if os.path.isdir(date_path):
                for image_file in sorted(os.listdir(date_path)):
                    image_path = os.path.join(date_path, image_file)
                    if os.path.isfile(image_path):
                        if image_file.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                            if image_path not in existing_paths:
                                new_images.append(Image(path=image_path, date=date_folder))
        if new_images:
            print(f"Added {len(new_images)} new images.")
            self.images.extend(new_images)
        else:
            print("No new images found.")

    def __call__(self, idx):
        return self.images[idx]
    
    def __dict__(self):
        return {
            "images": [img.__dict__() for img in self.images],
            "directory_path": self.directory_path}

    def __len__(self):
        return len(self.images)

    def __getitem__(self, index):
        return self.images[index]
    
    def __iter__(self):
        return self
    
    def __next__(self):
        if self.index == self.len:
            self.index = 0
            raise StopIteration
        self.index = self.index + 1
        return self.images[self.index-1]

class Profile:
    """
    Loads a profile from an XYZ file, extracting the matrix data after the 'OPD\t3\t1228800\t' line.
    Includes metadata: scale, magnification, date, description.
    """
    def __init__(self, path, date=None, description=None, scale=None, magnification=None):
        self.path = path
        self.filename = f"{os.path.basename(os.path.dirname(path))}\\{os.path.splitext(os.path.basename(path))[0]}"
        self.date = date
        self.description = description
        self.scale = scale
        self.magnification = magnification
        self.profile = None
        
    def _set_mean(self, m1, m2, s1, s2):
        if self.profile is None:
            self._load_profile()
        if self.profile is None:
            return
        
        z=self.profile[2]
        z1,z2=z[np.logical_and((m1-s1)<z, z<(m1+s1))],z[np.logical_and((m2-s2)<z, z<(m2+s2))]
        
        self.means = np.mean(z1), np.mean(z2)
        self.meansStd = np.std(z1), np.std(z2)
        self.dist = abs(self.means[0]-self.means[1])
        self.distStd = np.sqrt(self.meansStd[0]**2+self.meansStd[1]**2)

    def _load_profile(self):
        """Loads the profile data from the XYZ file."""
        if os.path.exists(self.path):
            self.profile = np.genfromtxt(self.path).transpose()*10e5
            
            z=self.profile[2]
            m1, m2 = np.mean(z[z<0]), np.mean(z[z>0])
            s1, s2 = np.std(z[z<0]), np.std(z[z>0])
            self._set_mean(m1, m2, s1, s2)
        else:
            raise FileNotFoundError(f"Image file not found at {self.path}")

    def show(self, ax=None, info=True):
        """Loads and displays the profile."""
        if ax==None:
            fig = plt.figure(figsize=(10, 5),constrained_layout=True)
            fig.canvas.toolbar_visible = False
            gs = fig.add_gridspec(2, 2)
            ax1 = fig.add_subplot(gs[:, 0]) 
            ax2 = fig.add_subplot(gs[0, 1])
            ax3 = fig.add_subplot(gs[1, 1])
            fig.tight_layout()
            
        else:
            ax1, ax2, ax3=ax

        if self.profile is None:
            self._load_profile()
        if self.profile is None:
            return
    
        x,y,z=self.profile
        x_unique = np.unique(x)
        y_unique = np.unique(y)
        
        Zz=z.reshape(len(y_unique), len(x_unique)).transpose()

        ax1.clear()
        ax2.clear()
        
        ax1.imshow(Zz,
           extent=[min(y),max(y), min(x),max(x)],
           origin="lower",
           aspect='equal',
           cmap='viridis')
        ax1.set_xlabel(r"Y [$\mu m$]")  # texto que quieras
        ax1.set_ylabel(r"X [$\mu m$]")
        ax1.set_title('Perfil de alturas medido')

        im=ax2.hist(z, bins=1000, color='black', alpha=0.7)
        ax2.set_xlabel(r"Altura [$\mu m$]")
        ax2.set_ylabel("Cuentas")
        ax2.set_title('Histograma de alturas')
        for m in self.means:
            ax2.axvline(m, color="blue")
        
        for d in [self.means[0]-self.meansStd[0], self.means[0]+self.meansStd[0], self.means[1]-self.meansStd[1], self.means[1]+self.meansStd[1]]:
            ax2.axvline(d, color="blue", alpha=0.3)
        
        ax2.grid(False)

        if info:
            ax3.clear()
            d = self.__dict__()
            info_text = '\n'.join([f"Mean {i}: {self.means[i]:.4f} +- {self.meansStd[i]:.4f}" for i in range(2)]+
                                  ["", f"Dist: {self.dist:.4f} +- {self.distStd:.4f}", ""]+
                                  [f"{k}: {v}" for k, v in d.items()])
            ax3.axis('off')
            ax3.text(0, 0.5, info_text, fontsize=11, va='center', ha='left', wrap=True, )


    @classmethod
    def from_dict(cls, data):
        """Creates a Profile instance from a dictionary."""
        return cls(
            path=data.get("path"),
            date=data.get("date"),
            description=data.get("description"),
            scale=data.get("scale"),
            magnification=data.get("magnification")
        )
        
    def __dict__(self):
        """Returns a dictionary representation of the profile's metadata."""
        return {
            "path": self.path,
            "date": self.date,
            "description": self.description,
            "scale": self.scale,
            "magnification": self.magnification
        }

class ProfileDataset:
    """
    Represents a collection of Profile objects with metadata.
    """
    def __init__(self, profiles=None, directory_path=None):
        self.profiles = profiles if profiles is not None else []
        self.directory_path = directory_path
        self.index = 0
        self.len = len(self.profiles)
    
    def show(self, idx=-1, info=True):
        fig = plt.figure(figsize=(8, 4),constrained_layout=True)
        fig.tight_layout()
        fig.canvas.toolbar_visible = False
        
        gs = fig.add_gridspec(2, 2)
        ax1 = fig.add_subplot(gs[:, 0]) 
        ax2 = fig.add_subplot(gs[0, 1])
        ax3 = fig.add_subplot(gs[1, 1])
        
        gs.tight_layout(fig)
        
        def plot_img(i):
            self.profiles[i].show((ax1,ax2, ax3), info=info)
        
        if idx != -1 and isinstance(idx, int):
            plot_img(idx)
            return
        
        if isinstance(idx, list):
            for i in idx:
                plot_img(i)
            return
            
        interact(plot_img, i=widgets.Dropdown(
            options=[(f"{p.filename}", i) for i, p in enumerate(self.profiles)],
            description='Image:',
            value=0
        ))

    def add_profile(self, profile):
        """Adds a Profile to the dataset."""
        if isinstance(profile, Profile):
            self.profiles.append(profile)
        else:
            raise TypeError("Only Profile objects can be added to the dataset.")

    def save_to_json(self, json_path):
        """Saves the dataset metadata to a JSON file."""
        dataset_data = self.__dict__()
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(dataset_data, f, indent=4, ensure_ascii=False)

    @classmethod
    def load_from_json(cls, json_path):
        """Loads a dataset from a JSON file."""
        with open(json_path, 'r', encoding='utf-8') as f:
            dataset_data = json.load(f)
            
        profiles = [Profile.from_dict(data) for data in dataset_data["profiles"]]
        return cls(profiles, dataset_data["directory_path"])

    @classmethod
    def load_from_directory(cls, directory_path):
        """
        Loads a dataset from a directory, using sub-folder names as dates.
        """
        profiles = []
        if not os.path.isdir(directory_path):
            print(f"Directory not found at {directory_path}")
            return cls(profiles)
        
        for date_folder in sorted(os.listdir(directory_path)):
            date_path = os.path.join(directory_path, date_folder)
            if os.path.isdir(date_path):
                for profile_file in sorted(os.listdir(date_path)):
                    profile_path = os.path.join(date_path, profile_file)
                    if os.path.isfile(profile_path):
                        if profile_file.lower().endswith('.xyz'):
                            profiles.append(Profile(path=profile_path, date=date_folder))
        return cls(profiles, directory_path)

    def update(self):
        """Checks the directory for new profiles and appends them if not already present."""
        if not self.directory_path or not os.path.isdir(self.directory_path):
            print(f"Directory not found at {self.directory_path}")
            return
        existing_paths = set(p.path for p in self.profiles)
        new_profiles = []
        for date_folder in sorted(os.listdir(self.directory_path)):
            date_path = os.path.join(self.directory_path, date_folder)
            if os.path.isdir(date_path):
                for profile_file in sorted(os.listdir(date_path)):
                    profile_path = os.path.join(date_path, profile_file)
                    if os.path.isfile(profile_path):
                        if profile_file.lower().endswith('.xyz'):
                            if profile_path not in existing_paths:
                                new_profiles.append(Profile(path=profile_path, date=date_folder))
        if new_profiles:
            print(f"Added {len(new_profiles)} new profiles.")
            self.profiles.extend(new_profiles)
            self.len = len(self.profiles)
        else:
            print("No new profiles found.")

    def __call__(self, idx):
        return self.profiles[idx]

    def __dict__(self):
        return {
            "profiles": [p.__dict__() for p in self.profiles],
            "directory_path": self.directory_path
        }

    def __len__(self):
        return len(self.profiles)

    def __getitem__(self, index):
        return self.profiles[index]

    def __iter__(self):
        self.index = 0
        self.len = len(self.profiles)
        return self

    def __next__(self):
        if self.index == self.len:
            self.index = 0
            raise StopIteration
        self.index = self.index + 1
        return self.profiles[self.index-1]