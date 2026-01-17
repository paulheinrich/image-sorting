from PIL import Image
from datetime import datetime
import os
import sys
import shutil
import pandas as pd
import click

## TODO

# Add recursive parameter
# Parameter to supply image file extensions?
# Maybe improve logging (use logging library or close logfile on error)?

@click.command
@click.option(
    '--input_dir', required = True, type = str,
    help = 'The directory containing the images to be sorted.'
)
@click.option(
    '--output_dir', type = str, default = None,
    help = 'The directory the images should be sorted to. Defaults to the input directory if not specified.'
)
@click.option(
    '--log_dir', type = str, default = None,
    help = 'The directory the log file and transfer report should be written to. Defaults to the output directory if not specified.'
)
@click.option(
    '--copy', type = bool, default = True,
    help = 'Should the images be copied? If "False", they will be moved. Defaults to "True".'
)
@click.option(
    '--hierarchical', type = bool, default = True,
    help = 'Sort images into hierarchical folders, i.e. month as a subfolder of year, or in folders with format year-month? Defaults to "True".'
)
@click.option(
    '--use_date_last_modified', type = bool, default = True,
    help = 'If the "datetime original" metadata slot is not available, should the "date last modifed" slot of the image file be used for sorting? Defaults to "True".'
)

def image_sorting(input_dir, output_dir, log_dir, copy, hierarchical, use_date_last_modified):

    input_dir = os.path.abspath(input_dir)

    if not os.path.exists(input_dir):
        sys.exit("Input directory " + input_dir + " does not exist.")

    if output_dir is None:
        output_dir = input_dir
    else:
        output_dir = os.path.abspath(output_dir)
        if not os.path.exists(output_dir):
            sys.exit("Output directory " + output_dir + " does not exist.")

    if log_dir is None:
        log_dir = output_dir
    else:
        log_dir = os.path.abspath(log_dir)

    run_iter = 1
    today = datetime.today().strftime('%Y-%m-%d')
    logfile_name = 'logfile_' + today + '_run-' + str(run_iter) + '.txt'
    logfile_path = os.path.join(log_dir, logfile_name)

    while os.path.exists(logfile_path):
        run_iter = run_iter + 1
        logfile_name = 'logfile_' + today + '_run-' + str(run_iter) + '.txt'
        logfile_path = os.path.join(log_dir, logfile_name)

    transfer_report_name = 'transfer_report_' + today + '_run-' + str(run_iter) + '.csv'
    transfer_report_path = os.path.join(log_dir, transfer_report_name)

    logfile = open(logfile_path, 'a')

    def get_date_time(image_path):
        with Image.open(image_path) as im:
            exif = im._getexif()

        if 36867 in exif.keys():
            date_time_type = 'original'
            date_time_original_str = exif[36867]
            date_time_original = datetime.strptime(date_time_original_str, '%Y:%m:%d %H:%M:%S')
            date_time = date_time_original
        else:
            # Get datetime last modified if datetime original is not available in metadata
            date_time_type = 'last_modified'
            date_time_modified_epoch = os.path.getmtime(image_path)
            date_time_modified = datetime.fromtimestamp(date_time_modified_epoch)
            date_time = date_time_modified

        return date_time, date_time_type

    image_regex = '.*\\.png$|.*\\.jpg$|.*\\.jpeg$|.*\\.bmp$'
    filenames = pd.Series(os.listdir(input_dir))
    is_image_filename = filenames.str.match(image_regex, case = False)
    image_filenames = filenames[is_image_filename]

    image_table = pd.DataFrame(
        {'filename': image_filenames}
    )

    image_table['input_path'] = image_table['filename'].apply(lambda x: os.path.join(input_dir, x))

    image_table['date_time'] = pd.Series(index = image_table.index, dtype = 'datetime64[ns]')
    image_table['date_time_type'] = pd.Series(index = image_table.index, dtype = 'object')

    for idx, image_path in image_table['input_path'].items():
        date_time_results = get_date_time(image_path = image_path)
        image_table.loc[idx, ['date_time']] = date_time_results[0]
        image_table.loc[idx, 'date_time_type'] = date_time_results[1]

    image_table['year'] = image_table['date_time'].dt.year.astype('str')
    image_table['month'] = image_table['date_time'].dt.month.astype('str')
    image_table['day'] = image_table['date_time'].dt.day.astype('str')

    image_table['month'] = image_table['month'].apply(lambda x: x if len(x) > 1 else '0' + x)
    image_table['day'] = image_table['day'].apply(lambda x: x if len(x) > 1 else '0' + x)

    image_table['year_month'] = image_table['year'].str.cat(image_table['month'], sep = "-")

    image_table['transferred'] = 'no'
    image_table['reason_no_transfer'] = ''

    date_folders = image_table['year_month'].unique()

    for date_folder in date_folders:
        if hierarchical:
            year_month = date_folder.split("-")
            curr_path_year = os.path.join(output_dir, year_month[0])

            if not os.path.exists(curr_path_year):
                os.mkdir(curr_path_year)
                print('Created directory ' + curr_path_year, file = logfile)

            curr_path = os.path.join(curr_path_year, year_month[1])
        else:
            curr_path = os.path.join(output_dir, date_folder)

        if not os.path.exists(curr_path):
            os.mkdir(curr_path)
            print('Created directory ' + curr_path, file = logfile)

    if hierarchical:
        image_table['output_path'] = image_table.apply(
            lambda x: os.path.join(output_dir, x.year, x.month, x.filename),
            axis = 1
        )
    else:
        image_table['output_path'] = image_table.apply(
            lambda x: os.path.join(output_dir, x.year_month, x.filename),
            axis = 1
        )

    for idx in image_table.index:
        image_file_exists = os.path.exists(image_table.loc[idx, 'output_path'])
        
        if image_file_exists:
            print('Did not transfer ' + image_table.loc[idx, 'input_path'] + ' as file ' + image_table.loc[idx, 'output_path'] + ' already exists', file = logfile)
            image_table.loc[idx, 'reason_no_transfer'] = 'duplicate'
        elif (not (image_table.loc[idx, 'date_time_type'] == 'original')) and (not use_date_last_modified):
            print('Did not transfer ' + image_table.loc[idx, 'input_path'] + ' as it has no datetime original metadata', file = logfile)
            image_table.loc[idx, 'reason_no_transfer'] = 'no_datetime_original'
        else:
            if copy:
                shutil.copy2(image_table.loc[idx, 'input_path'], image_table.loc[idx, 'output_path'])
            else:
                shutil.move(image_table.loc[idx, 'input_path'], image_table.loc[idx, 'output_path'])

            image_table.loc[idx, 'transferred'] = 'yes'
            print('Transferred ' + image_table.loc[idx, 'input_path'] + ' to ' + image_table.loc[idx, 'output_path'], file = logfile)

    image_table.to_csv(transfer_report_path, index = False)

    logfile.close()

if __name__ == '__main__':
    image_sorting()