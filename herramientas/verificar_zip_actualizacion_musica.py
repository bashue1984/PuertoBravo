"""Release gate for an audio-free update ZIP usable by older native updaters."""
import argparse
import zipfile


def comprobar(path):
    with zipfile.ZipFile(path) as z:
        executable = False
        for item in z.infolist():
            parts = [p.casefold() for p in item.filename.replace('\\', '/').split('/') if p]
            if parts and parts[-1] == 'puertobravo.exe':
                executable = True
            if any(parts[i:i+2] in (['data','musica'], ['data','radio']) for i in range(len(parts)-1)):
                raise ValueError('The bootstrap update ZIP must omit data/musica and data/radio')
        if not executable:
            raise ValueError('The update ZIP does not contain PuertoBravo.exe')
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip')
    comprobar(parser.parse_args().zip)
    print('Audio-free bootstrap check passed. Existing signature and release checks are still required.')
