// Fixed official resources; no user-supplied navigation or credentials.
export const resources = Object.freeze([
  {key:'account',url:'https://accounts.google.com/signin/recovery'},
  {key:'protection',url:'https://support.google.com/android/answer/9459346'},
  {key:'oem',url:'https://developer.android.com/studio/run/oem-usb'},
  {key:'samsungDriver',url:'https://developer.samsung.com/android-usb-driver'},
  {key:'samsungSupport',url:'https://www.samsung.com/us/support/service/'},
  {key:'pixelSupport',url:'https://support.google.com/pixelphone/'},
  {key:'motorolaSupport',url:'https://en-us.support.motorola.com/'},
  {key:'xiaomiSupport',url:'https://www.mi.com/global/support/'},
  {key:'oneplusSupport',url:'https://www.oneplus.com/support'},
  {key:'enterprise',url:'https://support.google.com/work/android/answer/14549362'},
  {key:'platform',url:'https://developer.android.com/tools/releases/platform-tools'},
].map(Object.freeze));
export function driverResources(os) {
  const keys = os === 'windows' ? ['oem','samsungDriver','platform'] : ['platform','oem'];
  return resources.filter(x=>keys.includes(x.key));
}
export function recoveryResources() {
  return resources.filter(x=>['account','protection','samsungSupport','pixelSupport','motorolaSupport','xiaomiSupport','oneplusSupport','enterprise'].includes(x.key));
}
export function hostFacts(value) {
  if (!Array.isArray(value) || value.length!==4 || !['linux','macos','windows'].includes(value[0]) || !['x86_64','aarch64','x86','arm'].includes(value[1]) || !['32','64'].includes(value[2]) || !['debug','release'].includes(value[3])) throw Error('host');
  return {os:value[0],arch:value[1],bits:value[2],profile:value[3]};
}
