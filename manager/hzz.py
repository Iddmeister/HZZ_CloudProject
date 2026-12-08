import atlasopenmagic as atom
import sys
import os.path
import uproot

MeV = 0.001
GeV = 1.0

defs = {
    r'Data':{'dids':['data']},
    r'Background $Z,t\bar{t},t\bar{t}+V,VVV$':{'dids': [410470,410155,410218,
                                                        410219,412043,364243,
                                                        364242,364246,364248,
                                                        700320,700321,700322,
                                                        700323,700324,700325], 'color': "#6b59d3" }, # purple
    r'Background $ZZ^{*}$':     {'dids': [700600],'color': "#ff0000" },# red
    r'Signal ($m_H$ = 125 GeV)':  {'dids': [345060, 346228, 346310, 346311, 346312,
                                          346340, 346341, 346342],'color': "#00cdff" },# light blue
}

skim = "exactly4lep"


def build_dataset():
    # atom.available_releases()
    atom.set_release('2025e-13tev-beta')
    # All keys for all samples
    samples = atom.build_dataset(defs, skim=skim, protocol='https', cache=False)

    return samples

def get_file_size(file):
    with uproot.open(file + ":analysis") as tree:
        return tree.num_entries
