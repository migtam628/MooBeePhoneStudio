// Fixed official resources; no user-supplied navigation or credentials.
export const resources = Object.freeze([
  {key:'account',url:'https://accounts.google.com/signin/recovery'},
  {key:'protection',url:'https://support.google.com/android/answer/9459346'},
  {key:'oem',url:'https://developer.android.com/studio/run/oem-usb'},
  {key:'samsungDriver',url:'https://developer.samsung.com/android-usb-driver'},
  {key:'samsungSupport',url:'https://www.samsung.com/us/support/service/'},
  {key:'platform',url:'https://developer.android.com/tools/releases/platform-tools'},
].map(Object.freeze));
export function driverResources(os) {
  const keys = os === 'windows' ? ['oem','samsungDriver','platform'] : ['platform','oem'];
  return resources.filter(x=>keys.includes(x.key));
}
export function recoveryResources() {
  return resources.filter(x=>['account','protection','samsungSupport'].includes(x.key));
}
export function hostFacts(value) {
  if (!Array.isArray(value) || value.length!==2 || !['linux','macos','windows'].includes(value[0]) || !['x86_64','aarch64','x86','arm'].includes(value[1])) throw Error('host');
  return {os:value[0],arch:value[1]};
}
