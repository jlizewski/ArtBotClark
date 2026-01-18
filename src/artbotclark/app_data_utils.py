import os
import platform

def get_user_data_dir(app_name='ArtBotClark'):
    """
    Get the platform-specific user data directory for the application.
    """
    if platform.system() == 'Windows':
        base_dir = os.environ.get('APPDATA', os.path.expanduser('~'))
        return os.path.join(base_dir, app_name)
    elif platform.system() == 'Darwin':  # macOS
        return os.path.expanduser(f'~/Library/Application Support/{app_name}')
    elif platform.system() == 'Linux':
        return os.path.expanduser(f'~/.local/share/{app_name}')
    else:
        return os.path.expanduser(f'~/.{app_name}')

def save_app_data(data, format_type, filename):
    """
    Save the input data in the specified format to the platform's standard user data directory.

    Args:
        data: The data to save (can be any serializable object).
        format_type (str): The format to save in ('json', 'pickle', 'txt').
        filename (str): The name of the file to save to.
    """
    data_dir = get_user_data_dir()
    os.makedirs(data_dir, exist_ok=True)
    filepath = os.path.join(data_dir, filename)
    
    if format_type == 'json':
        import json
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)
    elif format_type == 'pickle':
        import pickle
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)
    elif format_type == 'txt':
        with open(filepath, 'w') as f:
            f.write(str(data))
    else:
        raise ValueError(f"Unsupported format: {format_type}. Supported formats: 'json', 'pickle', 'txt'")
    
def load_app_data(format_type, filename):
    """
    Load data from the platform's standard user data directory in the specified format.

    Args:
        format_type (str): The format to load from ('json', 'pickle', 'txt').
        filename (str): The name of the file to load from.

    Returns:
        The loaded data.
    """
    data_dir = get_user_data_dir()
    filepath = os.path.join(data_dir, filename)
    
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"No such file: {filepath}")
    
    if format_type == 'json':
        import json
        with open(filepath, 'r') as f:
            return json.load(f)
    elif format_type == 'pickle':
        import pickle
        with open(filepath, 'rb') as f:
            return pickle.load(f)
    elif format_type == 'txt':
        with open(filepath, 'r') as f:
            return f.read()
    else:
        raise ValueError(f"Unsupported format: {format_type}. Supported formats: 'json', 'pickle', 'txt'")