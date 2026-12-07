from matplotlib.ticker import AutoMinorLocator # for minor ticks
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import awkward as ak
import pathlib


MeV = 0.001
GeV = 1.0

lumi = 36.6 # fb-1 # data size of the full release
fraction = 0.1 # reduce this is if you want the code to run quicker

xmin = 80 * GeV
xmax = 250 * GeV


# Histogram bin setup
step_size = 2.5 * GeV
bin_edges = np.arange(start=xmin, # The interval includes this value
                    stop=xmax+step_size, # The interval doesn't include this value
                    step=step_size ) # Spacing between values
bin_centres = np.arange(start=xmin+step_size/2, # The interval includes this value
                        stop=xmax+step_size/2, # The interval doesn't include this value
                        step=step_size ) # Spacing between values


def compile_data(all_calcs, results_path):

    finished_calcs = all_calcs[all_calcs["state"] == "finished"]

    colors = ["#6b59d3", "red", "green", "cyan"]


    samples = {
        "Data":{"color":colors[0]},
        r'Background $Z,t\bar{t},t\bar{t}+V,VVV$':{"color":colors[1]},
        r'Background $ZZ^{*}$':{"color":colors[2]},
        r'Signal ($m_H$ = 125 GeV)':{"color":colors[3]},
    }
    all_data = {
        "Data":ak.Array({"mass":[], "totalWeight":[]}),
        r'Background $Z,t\bar{t},t\bar{t}+V,VVV$':ak.Array({"mass":[], "totalWeight":[]}),
        r'Background $ZZ^{*}$':ak.Array({"mass":[], "totalWeight":[]}),
        r'Signal ($m_H$ = 125 GeV)':ak.Array({"mass":[], "totalWeight":[]}),
    }


    for i, sample_type in enumerate(np.unique(all_calcs["sample_type"])):

        typed_finished = finished_calcs[finished_calcs["sample_type"] == sample_type]

        samples[sample_type] = {"list":typed_finished["input_file"].values, "color":colors[i]}

        frames = []

        for f in typed_finished["output_file"]:

            data = ak.from_json(pathlib.Path(f"{results_path}{f}"))
            frames.append(data)

        if len(frames) > 0:
            all_data[sample_type] = ak.concatenate(frames)

    return samples, all_data

def plot_image(history_path, results_path, output_path):

    all_calcs = pd.read_csv(history_path)

    samples, all_data = compile_data(all_calcs, results_path)

    data_points = ak.to_numpy(all_data['Data']['mass'])

    data_x,_ = np.histogram(data_points,
                            bins=bin_edges ) # histogram the data
    data_x_errors = np.sqrt( data_x ) # statistical error on the data

    signal_x = np.array([])

    if r'Signal ($m_H$ = 125 GeV)' in all_data:
        signal_x = ak.to_numpy(all_data[r'Signal ($m_H$ = 125 GeV)']['mass']) # histogram the signal
        signal_weights = ak.to_numpy(all_data[r'Signal ($m_H$ = 125 GeV)'].totalWeight) # get the weights of the signal events
        signal_color = samples[r'Signal ($m_H$ = 125 GeV)']['color'] # get the colour for the signal bar


    mc_x = [] # define list to hold the Monte Carlo histogram entries
    mc_weights = [] # define list to hold the Monte Carlo weights
    mc_colors = [] # define list to hold the colors of the Monte Carlo bars
    mc_labels = [] # define list to hold the legend labels of the Monte Carlo bars

    for s in samples: # loop over samples
        if s not in ['Data', r'Signal ($m_H$ = 125 GeV)']: # if not data nor signal
            
            # for s2 in all_data[s]:
            #     mc_x.append( ak.to_numpy(s2['mass']) ) # append to the list of Monte Carlo histogram entries
            #     mc_weights.append( ak.to_numpy(s2.totalWeight) ) # append to the list of Monte Carlo weights
            #     mc_colors.append( samples[s]['color'] ) # append to the list of Monte Carlo bar colors
            #     mc_labels.append( s ) # append to the list of Monte Carlo legend labels

            mc_x.append( ak.to_numpy(all_data[s]['mass']) ) # append to the list of Monte Carlo histogram entries
            mc_weights.append( ak.to_numpy(all_data[s].totalWeight) ) # append to the list of Monte Carlo weights
            mc_colors.append( samples[s]['color'] ) # append to the list of Monte Carlo bar colors
            mc_labels.append(f"({len(mc_x[-1])}) " + s ) # append to the list of Monte Carlo legend labels

    # *************
    # Main plot
    # *************
    fig, main_axes = plt.subplots(figsize=(12, 8))

    # plot the data points
    main_axes.errorbar(x=bin_centres, y=data_x, yerr=data_x_errors,
                        fmt='ko', # 'k' means black and 'o' is for circles
                        label=f'({len(data_points)}) Data')

    mc_heights = np.array([])


    # plot the Monte Carlo bars
    mc_heights = main_axes.hist(mc_x, bins=bin_edges,
                                weights=mc_weights, stacked=True,
                                color=mc_colors, label=mc_labels)

    mc_x_tot = mc_heights[0][-1] # stacked background MC y-axis value

    # calculate MC statistical uncertainty: sqrt(sum w^2)
    mc_x_err = np.sqrt(np.histogram(np.hstack(mc_x), bins=bin_edges, weights=np.hstack(mc_weights)**2)[0])

    # plot the signal bar
    signal_heights = main_axes.hist(signal_x, bins=bin_edges, bottom=mc_x_tot,
                    weights=signal_weights, color=signal_color,
                    label=fr'({len(signal_x)}) Signal ($m_H$ = 125 GeV)')

    # plot the statistical uncertainty
    main_axes.bar(bin_centres, # x
                    2*mc_x_err, # heights
                    alpha=0.5, # half transparency
                    bottom=mc_x_tot-mc_x_err, color='none',
                    hatch="////", width=step_size, label='Stat. Unc.' )

    # set the x-limit of the main axes
    main_axes.set_xlim( left=xmin, right=xmax )

    # separation of x axis minor ticks
    main_axes.xaxis.set_minor_locator( AutoMinorLocator() )

    # set the axis tick parameters for the main axes
    main_axes.tick_params(which='both', # ticks on both x and y axes
                            direction='in', # Put ticks inside and outside the axes
                            top=True, # draw ticks on the top axis
                            right=True ) # draw ticks on right axis

    # x-axis label
    main_axes.set_xlabel(r'4-lepton invariant mass $\mathrm{m_{4l}}$ [GeV]',
                        fontsize=13, x=1, horizontalalignment='right' )

    # write y-axis label for main axes
    main_axes.set_ylabel('Events / '+str(step_size)+' GeV',
                            y=1, horizontalalignment='right')

    # set y-axis limits for main axes
    # main_axes.set_ylim( bottom=0, top=np.amax(data_x)*2.0 )
    # main_axes.set_ylim( bottom=0, top=3 )


    # add minor ticks on y-axis for main axes
    main_axes.yaxis.set_minor_locator( AutoMinorLocator() )

    # Add text 'ATLAS Open Data' on plot
    plt.text(0.1, # x
                0.93, # y
                'ATLAS Open Data', # text
                transform=main_axes.transAxes, # coordinate system used is that of main_axes
                fontsize=16 )


    # Add energy and luminosity
    lumi_used = str(lumi*fraction) # luminosity to write on the plot
    plt.text(0.1, # x
                0.82, # y
                r'$\sqrt{s}$=13 TeV,$\int$L dt = '+lumi_used+' fb$^{-1}$', # text
                transform=main_axes.transAxes,fontsize=16 ) # coordinate system used is that of main_axes

    # Add a label for the analysis carried out
    plt.text(0.1, # x
                0.76, # y
                r'$H \rightarrow ZZ^* \rightarrow 4\ell$', # text
                transform=main_axes.transAxes,fontsize=16 ) # coordinate system used is that of main_axes

    # draw the legend
    my_legend = main_axes.legend( frameon=False, fontsize=16, loc="upper right") # no box around the legend

    fig.savefig(output_path, bbox_inches="tight")
    # plt.show()
    plt.close()

