// Trusted private PID/network namespace anchor, never generated test code.
// The target joins this owned PID namespace. Linux kills namespace processes
// when its PID1 exits, independently bounding the target if the host disappears.
if (process.pid !== 1 || process.getuid() !== 1000) process.exit(3);
process.on('SIGTERM', () => process.exit(0));
process.on('SIGINT', () => process.exit(0));
setTimeout(() => process.exit(124), 225000);
setInterval(() => {}, 1000);
