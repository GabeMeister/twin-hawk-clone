// Pages can't limit how often someone calls, so the Worker handles every score request.
export const onRequest = ({ request, env }) => env.SCORES.fetch(request);
