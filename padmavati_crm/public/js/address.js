frappe.ui.form.on('Address', {
  refresh: function (frm) {
    if (frm.doc.custom_latitude && frm.doc.custom_longitude) {
      const latlng = [frm.doc.custom_latitude, frm.doc.custom_longitude]
      const map = frm.fields_dict['custom_map'].map
      if (map) {
        map.setView(latlng, 16)
        const marker = L.marker(latlng, {
          draggable: false
        }).addTo(map)
        marker.bindPopup(frm.doc.name).openPopup()
        marker.on('click', function () {
          map.setZoom(8)
          map.panTo(latlng)
        })
      } else {
        console.log('Map is not initialized yet.')
      }
    } else {
      console.log('Latitude and longitude are not available.')
    }
  },
  custom_update_coords: function (frm) {
    frm.call('getLatLng')
    frm.refresh_field('custom_map')
  }
})
