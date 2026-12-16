for lat in $(seq 4 15); do for lon in $(seq -7 3); do
  la=$(printf "N%02d_00" $lat); if [ $lon -lt 0 ]; then lo=$(printf "W%03d_00" $((-lon))); else lo=$(printf "E%03d_00" $lon); fi
  n=Copernicus_DSM_COG_30_${la}_${lo}_DEM
  echo "https://copernicus-dem-90m.s3.amazonaws.com/$n/$n.tif"
done; done
