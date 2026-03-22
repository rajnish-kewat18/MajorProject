export const LAND_FEATURE_COLOURS = {
  Building: '#e88438',
  Land: '#bf8d58',
  Vegetation: '#5cba60',
  Water: '#5c97d8',
  Road: '#7c8591',
}

export const LAND_FEATURE_LIST = Object.entries(LAND_FEATURE_COLOURS).map(([label, colour]) => ({
  label,
  colour,
}))
