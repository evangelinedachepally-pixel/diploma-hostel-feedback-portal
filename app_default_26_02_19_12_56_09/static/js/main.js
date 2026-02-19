document.addEventListener('DOMContentLoaded', function() {
    const searchInput = document.getElementById('collegeSearch');
    const table = document.getElementById('collegeTable');

    if (searchInput && table) {
        searchInput.addEventListener('keyup', function() {
            const filter = searchInput.value.toLowerCase();
            const rows = table.getElementsByTagName('tr');

            for (let i = 1; i < rows.length; i++) {
                const nameCol = rows[i].getElementsByClassName('college-name')[0];
                const codeCol = rows[i].getElementsByTagName('td')[1];
                
                if (nameCol || codeCol) {
                    const txtValue = (nameCol ? nameCol.textContent : '') + (codeCol ? codeCol.textContent : '');
                    if (txtValue.toLowerCase().indexOf(filter) > -1) {
                        rows[i].style.display = "";
                    } else {
                        rows[i].style.display = "none";
                    }
                }
            }
        });
    }
});
