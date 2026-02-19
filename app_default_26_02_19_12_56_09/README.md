# Diploma Hostel Feedback Portal

A professional web-based portal for diploma students to find, view, and review college hostels. It features a unique 3-digit college coding system and restricted access for admin management.

## Features

### Public Portal
- **Opening View**: Displays "Diploma Hostel Feedback Portal" with a complete list of colleges.
- **Search Logic**: Real-time filtering by College Name or 3-digit College Code.
- **Detailed View**: View college photos, weekly food menus, and verified student reviews.
- **Secure Reviews**: Students must provide a pre-authorized PIN and a mandatory photo proof to review.

### Admin Panel (Hidden)
- **Restricted Access**: Accessible only via the `/admin/login` path.
- **Single Admin Account**: The system supports one admin who can update their own username and password.
- **Full CRUD Management**: Admin can Add, Edit, and Delete Colleges.
- **Media & Content**: Admin can manage photo galleries, weekly menus, and valid student PINs for each college.
- **Database Validation**: College codes are strictly validated to be exactly 3 digits.

## Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

## Installation

1.  **Clone the project** or download the files.
2.  **Install dependencies**:
    