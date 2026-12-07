// getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'dotted.method') -> /api/method/dotted.method
export const getUrl = (base, resource, path) => `${base}/${resource}/${path}`;
export default getUrl;
