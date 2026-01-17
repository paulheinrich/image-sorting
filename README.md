# Image sorting

This is a Python script with CLI for sorting images (*png*, *jpeg*, *bmp*) in a given directory
into folders based on their date-time metadata. Currently, the script performs sorting by year and month,
either hierarchical, with a folder for year and subfolders for months, or with folders in the format year-month.

Example for hierarchical sorting:

* 2023
    * 01
    * 02
    * 08
    * 11

Example for year-month format:

* 2023-01
* 2023-02
* 2023-08
* 2023-11

## Dependencies

Image sorting requires *Python* >= 3.11, as well as the packages *Pillow*, *pandas* and *click*.

## Usage

Image sorting can be run from the command line by invoking it with the *Python* interpreter and command line arguments.
For detailed usage instructions, run `python image_sorting.py --help` from the directory where the *image_sorting.py* script is located.

An example for basic usage:

`python image_sorting.py --input_dir=directory/with/images/to/sort --output_dir=directory/for/sorted/images`

The directory paths can be provided either as absolute paths, or as paths relative to the current working directory where the script is started.
By default, the script will copy and not move the images. If `output_dir` is not specified, images will be sorted
into `input_dir`. Currently, sorting is only performed non-recursively, for the input directory itself, and subfolders
are ignored. Files that are not *png*, *jpeg/jpg* or *bmp* are also ignored. If a file with the same name already exists in the output
directory in the sorted folder structure, it will not be transferred. Similarly, no transfer/sorting will happen if the *datetime original*
metadata slot does not exist and `use_date_last_modified` is `False`, so that sorting based on *date last modifed* should not be done.

### Logfile and transfer report table

When running, the script creates a logfile *logfile_yyyy-mm-dd_run-x.txt* that states what directories were created and
whether a given image file was transferred or not. Additionally, a transfer report table in csv format (*transfer_report_yyyy-mm-dd_run-x.csv*)
is created once finished. The transfer report table makes it easier to track what images have (not) been sorted, and for what reason.
It contains, for each image file, the following fields:

* filename: The image filename
* input_path: The absolute input path
* date_time: Date and time extracted from image metadata
* date_time_type: The type of date-time metadata, either *original* or *last_modified*
* year, month, day: Year (yyyy), month (mm) and day (dd) extracted from the date-time metadata
* year_month: year and month in yyyy-mm format
* transferred: Has the image been transferred (*yes/no*)?
* reason_no_transfer: If transfer did not happen, for what reason (*duplicate, no_datetime_original*)
* output_path: The absolute output path after sorting

Logfile and transfer report table are written to the output directory, if not specified otherwise via
the parameter `log_dir`.